import secrets
from datetime import datetime
from typing import Any
from uuid import UUID

from app.database import AsyncSession
from app.jobs import registry
from app.jobs import repository as jobs_repo
from app.jobs.errors import HoldLost
from app.jobs.models import Job

MAX_ATTEMPTS = 5
CLEAN_DAYS = 30
CLEAN_KIND = "jobs.clean"
OAUTH_CLEAN_KIND = "oauth.clean"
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


async def release(
    session: AsyncSession,
    job_id: UUID,
    token: str,
    *,
    refund_attempt: bool = False,
    delay_seconds: float | None = None,
    error: str | None = None,
) -> bool:
    return await jobs_repo.release_job(
        session,
        job_id,
        token,
        refund_attempt=refund_attempt,
        delay_seconds=delay_seconds,
        error=error,
    )


async def stop(session: AsyncSession, job_id: UUID, token: str, error: str) -> bool:
    return await jobs_repo.stop_job(session, job_id, token, error[:500])


async def reclaim_expired(session: AsyncSession) -> int:
    return await jobs_repo.reclaim_expired_everywhere(session, MAX_ATTEMPTS)


async def clean_old_done(session: AsyncSession) -> int:
    return await jobs_repo.delete_done_before_everywhere(session, CLEAN_DAYS)


async def enqueue_clock_jobs(session: AsyncSession) -> int:
    today = await jobs_repo.current_utc_date_everywhere(session)
    added = 0
    if await add(session, CLEAN_KIND, once_key=f"{CLEAN_KIND}:{today.isoformat()}") is not None:
        added += 1
    if (
        registry.lookup(OAUTH_CLEAN_KIND) is not None
        and await add(session, OAUTH_CLEAN_KIND, once_key=f"{OAUTH_CLEAN_KIND}:{today.isoformat()}")
        is not None
    ):
        added += 1
    return added


async def list_active(session: AsyncSession) -> list[Job]:
    return await jobs_repo.list_active_everywhere(session)


async def delete_waiting_for_member(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
) -> int:
    return await jobs_repo.delete_waiting_for_member(session, organization_id, user_id)
