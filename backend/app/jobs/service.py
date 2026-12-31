import secrets
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from app.database import AsyncSession
from app.jobs import registry
from app.jobs import repository as jobs_repo
from app.jobs import repository_keys as keys_repo
from app.jobs.errors import HoldLost
from app.jobs.models import Job

CLEAN_DAYS = 30
CLEAN_KIND = "jobs.clean"
CHANNEL = jobs_repo.CHANNEL


async def add(
    session: AsyncSession,
    kind: str,
    *,
    organization_id: UUID | None = None,
    user_id: UUID | None = None,
    payload: dict[str, Any] | None = None,
    run_at: datetime | None = None,
    lock_key: str | None = None,
    once_key: str | None = None,
) -> Job | None:
    handler = registry.get(kind)
    job = await jobs_repo.insert_job(
        session,
        kind=kind,
        lane=handler.lane.value,
        organization_id=organization_id,
        user_id=user_id,
        payload=payload or {},
        run_at=run_at,
        lock_key=lock_key,
        once_key=once_key,
    )
    if job is not None:
        await jobs_repo.notify(session, handler.lane.value)
    return job


async def push_back(
    session: AsyncSession,
    kind: str,
    *,
    organization_id: UUID | None = None,
    user_id: UUID | None = None,
    payload: dict[str, Any] | None = None,
    run_at: datetime | None = None,
    lock_key: str | None = None,
    once_key: str,
    longest: timedelta | None = None,
) -> Job | None:
    handler = registry.get(kind)
    job = await jobs_repo.push_back_job(
        session,
        kind=kind,
        lane=handler.lane.value,
        organization_id=organization_id,
        user_id=user_id,
        payload=payload or {},
        run_at=run_at,
        lock_key=lock_key,
        once_key=once_key,
        longest=longest,
    )
    if job is not None:
        await jobs_repo.notify(session, handler.lane.value)
    return job


async def take(
    session: AsyncSession,
    lane: registry.Lane,
    *,
    busy_orgs: list[UUID],
) -> Job | None:
    token = secrets.token_hex(16)
    return await jobs_repo.take_everywhere(
        session,
        lane=lane.value,
        token=token,
        busy_orgs=busy_orgs,
        repeating=registry.repeating_kinds(),
    )


async def renew(session: AsyncSession, job_id: UUID, token: str) -> bool:
    return await jobs_repo.renew_hold(session, job_id, token)


async def finish(session: AsyncSession, job_id: UUID, token: str) -> bool:
    return await jobs_repo.finish_job(session, job_id, token)


async def require_finish(session: AsyncSession, job_id: UUID, token: str) -> None:
    if not await jobs_repo.finish_job(session, job_id, token):
        raise HoldLost(f"Hold lost for job {job_id}")


async def add_to_payload(
    session: AsyncSession, job_id: UUID, token: str, values: dict[str, Any]
) -> None:
    if not await jobs_repo.add_to_payload(session, job_id, token, values):
        raise HoldLost(f"Hold lost for job {job_id}")


async def release(
    session: AsyncSession,
    job: Job,
    token: str,
    *,
    refund_attempt: bool = False,
    delay_seconds: float | None = None,
    error: str | None = None,
) -> bool:
    released = await jobs_repo.release_job(
        session,
        job.id,
        token,
        refund_attempt=refund_attempt,
        delay_seconds=delay_seconds,
        error=error,
    )
    handler = registry.lookup(job.kind)
    if released and delay_seconds is not None and handler is not None and handler.on_wait:
        await handler.on_wait(session, job)
    return released


async def _tell_stopped(session: AsyncSession, job: Job) -> None:
    handler = registry.lookup(job.kind)
    if handler is not None and handler.on_stop is not None:
        await handler.on_stop(session, job)


async def stop(session: AsyncSession, job: Job, token: str, error: str) -> bool:
    stopped = await jobs_repo.stop_job(session, job.id, token, error[:500])
    if stopped:
        await _tell_stopped(session, job)
    return stopped


async def restart(session: AsyncSession, organization_id: UUID, once_key: str) -> bool:
    lane = await jobs_repo.restart_job(session, organization_id, once_key)
    if lane is not None:
        await jobs_repo.notify(session, lane)
    return lane is not None


async def start_now(session: AsyncSession, organization_id: UUID, once_key: str) -> bool:
    lane = await jobs_repo.start_waiting_job(session, organization_id, once_key)
    if lane is not None:
        await jobs_repo.notify(session, lane)
    return lane is not None


async def get_by_keys(
    session: AsyncSession, organization_id: UUID, once_keys: list[str]
) -> dict[str, Job]:
    found = await keys_repo.list_by_keys(session, organization_id, once_keys)
    return {job.once_key: job for job in found if job.once_key is not None}


async def list_stopped(
    session: AsyncSession, organization_id: UUID, once_keys: list[str]
) -> set[str]:
    return await keys_repo.list_stopped_keys(session, organization_id, once_keys)


async def list_active_locks(
    session: AsyncSession, organization_id: UUID, kind: str, lock_keys: list[str]
) -> set[str]:
    lane = registry.get(kind).lane.value
    return await keys_repo.list_active_locks(session, organization_id, kind, lane, lock_keys)


async def reclaim_expired(session: AsyncSession) -> int:
    tries = {lane.value: most for lane, most in registry.LANE_TRIES.items()}
    stopped = await jobs_repo.stop_expired_everywhere(session, tries)
    for job in stopped:
        await _tell_stopped(session, job)
    return len(stopped) + await jobs_repo.requeue_expired_everywhere(session)


async def clean_old_done(session: AsyncSession) -> int:
    return await jobs_repo.delete_done_before_everywhere(session, CLEAN_DAYS)


async def enqueue_clock_jobs(session: AsyncSession) -> int:
    today = await jobs_repo.current_utc_date_everywhere(session)
    added = [
        await add(session, kind, once_key=f"{kind}:{today.isoformat()}")
        for kind in registry.daily_kinds()
    ]
    for kind, find_due in registry.list_timed():
        due = await find_due(session)
        known = await keys_repo.list_known_keys_everywhere(session, [one.once_key for one in due])
        added += [
            await add(
                session,
                kind,
                organization_id=one.organization_id,
                user_id=one.user_id,
                lock_key=one.lock_key,
                once_key=one.once_key,
            )
            for one in due
            if one.once_key not in known
        ]
    return sum(job is not None for job in added)


async def list_active(session: AsyncSession) -> list[Job]:
    return await jobs_repo.list_active_everywhere(session)


async def delete_waiting_for_member(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
) -> int:
    return await jobs_repo.delete_waiting_for_member(session, organization_id, user_id)
