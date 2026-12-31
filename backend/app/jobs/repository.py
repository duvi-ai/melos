from datetime import date, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import ARRAY, Text, bindparam, case, delete, func, select, text, update
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.dialects.postgresql import Insert, insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.jobs.models import Job

CHANNEL = "jobs"

_TAKE_SQL = text("""
UPDATE jobs
SET
    state = 'running',
    held_by = :token,
    held_until = now() + interval '2 minutes',
    attempts = attempts + 1,
    once_key = CASE WHEN kind = ANY(:repeating) THEN NULL ELSE once_key END,
    updated_at = now()
WHERE id = (
    SELECT j.id
    FROM jobs j
    WHERE j.lane = :lane
      AND j.state = 'waiting'
      AND j.run_at <= now()
      AND (j.organization_id IS NULL OR NOT (j.organization_id = ANY(:busy_orgs)))
      AND (
          j.lock_key IS NULL
          OR NOT EXISTS (
              SELECT 1
              FROM jobs o
              WHERE o.lock_key = j.lock_key
                AND (
                    o.state = 'running'
                    OR (
                        o.state = 'waiting'
                        AND o.run_at <= now()
                        AND (o.run_at, o.id) < (j.run_at, j.id)
                    )
                )
          )
      )
    ORDER BY j.run_at, j.id
    FOR UPDATE SKIP LOCKED
    LIMIT 1
)
RETURNING *
""").bindparams(
    bindparam("busy_orgs", type_=ARRAY(PG_UUID(as_uuid=True))),
    bindparam("repeating", type_=ARRAY(Text)),
)


async def notify(session: AsyncSession, lane: str) -> None:
    await session.execute(
        text("SELECT pg_notify(:channel, :lane)"),
        {"channel": CHANNEL, "lane": lane},
    )


def _new_job(*, run_at: datetime | None, **values: Any) -> Insert:
    if run_at is not None:
        values["run_at"] = run_at
    return insert(Job).values(**values)


async def insert_job(
    session: AsyncSession,
    *,
    kind: str,
    lane: str,
    organization_id: UUID | None,
    user_id: UUID | None,
    payload: dict[str, Any],
    run_at: datetime | None,
    lock_key: str | None,
    once_key: str | None,
) -> Job | None:
    statement = _new_job(
        kind=kind,
        lane=lane,
        organization_id=organization_id,
        user_id=user_id,
        payload=payload,
        run_at=run_at,
        lock_key=lock_key,
        once_key=once_key,
    )
    if once_key is not None:
        statement = statement.on_conflict_do_nothing(index_elements=["once_key"])
    result = await session.execute(statement.returning(Job))
    return result.scalar_one_or_none()


async def push_back_job(
    session: AsyncSession,
    *,
    kind: str,
    lane: str,
    organization_id: UUID | None,
    user_id: UUID | None,
    payload: dict[str, Any],
    run_at: datetime | None,
    lock_key: str | None,
    once_key: str,
    longest: timedelta | None,
) -> Job | None:
    statement = _new_job(
        kind=kind,
        lane=lane,
        organization_id=organization_id,
        user_id=user_id,
        payload=payload,
        run_at=run_at,
        lock_key=lock_key,
        once_key=once_key,
    )
    next_run_at = statement.excluded.run_at if run_at is not None else func.now()
    if longest is not None:
        next_run_at = func.least(next_run_at, Job.created_at + longest)
    statement = statement.on_conflict_do_update(
        index_elements=["once_key"],
        set_={
            "run_at": next_run_at,
            "payload": statement.excluded.payload,
            "updated_at": func.now(),
        },
        where=Job.state == "waiting",
    )
    result = await session.execute(statement.returning(Job))
    return result.scalar_one_or_none()


async def take_everywhere(
    session: AsyncSession,
    *,
    lane: str,
    token: str,
    busy_orgs: list[UUID],
    repeating: list[str],
) -> Job | None:
    statement = select(Job).from_statement(_TAKE_SQL)
    try:
        async with session.begin_nested():
            result = await session.execute(
                statement,
                {
                    "lane": lane,
                    "token": token,
                    "busy_orgs": busy_orgs,
                    "repeating": repeating,
                },
            )
            return result.scalar_one_or_none()
    except IntegrityError:
        return None


async def renew_hold(session: AsyncSession, job_id: UUID, token: str) -> bool:
    result = await session.execute(
        update(Job)
        .where(Job.id == job_id, Job.state == "running", Job.held_by == token)
        .values(
            held_until=func.now() + text("interval '2 minutes'"),
            updated_at=func.now(),
        )
        .returning(Job.id)
    )
    return result.scalar_one_or_none() is not None


async def finish_job(session: AsyncSession, job_id: UUID, token: str) -> bool:
    result = await session.execute(
        update(Job)
        .where(Job.id == job_id, Job.state == "running", Job.held_by == token)
        .values(
            state="done",
            held_by=None,
            held_until=None,
            error=None,
            finished_at=func.now(),
            updated_at=func.now(),
        )
        .returning(Job.id)
    )
    return result.scalar_one_or_none() is not None


async def release_job(
    session: AsyncSession,
    job_id: UUID,
    token: str,
    *,
    refund_attempt: bool,
    delay_seconds: float | None,
    error: str | None,
) -> bool:
    values: dict[str, Any] = {
        "state": "waiting",
        "held_by": None,
        "held_until": None,
        "updated_at": func.now(),
    }
    if refund_attempt:
        values["attempts"] = func.greatest(0, Job.attempts - 1)
    if delay_seconds is not None:
        values["run_at"] = func.now() + timedelta(seconds=delay_seconds)
    else:
        values["run_at"] = func.now()
    if error is not None:
        values["error"] = error
    result = await session.execute(
        update(Job)
        .where(Job.id == job_id, Job.state == "running", Job.held_by == token)
        .values(**values)
        .returning(Job.id)
    )
    return result.scalar_one_or_none() is not None


async def stop_job(session: AsyncSession, job_id: UUID, token: str, error: str) -> bool:
    result = await session.execute(
        update(Job)
        .where(Job.id == job_id, Job.state == "running", Job.held_by == token)
        .values(
            state="stopped",
            held_by=None,
            held_until=None,
            error=error,
            finished_at=func.now(),
            updated_at=func.now(),
        )
        .returning(Job.id)
    )
    return result.scalar_one_or_none() is not None


async def restart_job(session: AsyncSession, organization_id: UUID, once_key: str) -> str | None:
    return await session.scalar(
        update(Job)
        .where(
            Job.organization_id == organization_id,
            Job.once_key == once_key,
            Job.state == "stopped",
        )
        .values(
            state="waiting",
            attempts=0,
            run_at=func.now(),
            error=None,
            finished_at=None,
            updated_at=func.now(),
        )
        .returning(Job.lane)
    )


async def list_stopped_keys(
    session: AsyncSession, organization_id: UUID, once_keys: list[str]
) -> set[str]:
    result = await session.scalars(
        select(Job.once_key).where(
            Job.organization_id == organization_id,
            Job.once_key.in_(once_keys),
            Job.state == "stopped",
        )
    )
    return {key for key in result if key is not None}


async def list_known_keys_everywhere(session: AsyncSession, once_keys: list[str]) -> set[str]:
    if not once_keys:
        return set()
    result = await session.scalars(
        select(Job.once_key).where(
            Job.once_key == func.any(bindparam("keys", once_keys, type_=ARRAY(Text)))
        )
    )
    return {key for key in result if key is not None}


async def list_active_locks(
    session: AsyncSession, organization_id: UUID, kind: str, lane: str, lock_keys: list[str]
) -> set[str]:
    result = await session.scalars(
        select(Job.lock_key).where(
            Job.organization_id == organization_id,
            Job.kind == kind,
            Job.lane == lane,
            Job.lock_key.in_(lock_keys),
            Job.state.in_(("waiting", "running")),
        )
    )
    return {key for key in result if key is not None}


async def stop_expired_everywhere(session: AsyncSession, tries: dict[str, int]) -> list[Job]:
    result = await session.scalars(
        update(Job)
        .where(
            Job.state == "running",
            Job.held_until <= func.now(),
            Job.attempts >= case(tries, value=Job.lane),
        )
        .values(
            state="stopped",
            held_by=None,
            held_until=None,
            error=func.coalesce(Job.error, "Hold expired"),
            finished_at=func.now(),
            updated_at=func.now(),
        )
        .returning(Job)
    )
    return list(result)


async def requeue_expired_everywhere(session: AsyncSession) -> int:
    result = await session.scalars(
        update(Job)
        .where(Job.state == "running", Job.held_until <= func.now())
        .values(
            state="waiting",
            held_by=None,
            held_until=None,
            updated_at=func.now(),
        )
        .returning(Job.id)
    )
    return len(result.all())


async def delete_done_before_everywhere(session: AsyncSession, days: int) -> int:
    result = await session.execute(
        delete(Job)
        .where(
            Job.state == "done",
            Job.finished_at < func.now() - timedelta(days=days),
        )
        .returning(Job.id)
    )
    return len(result.scalars().all())


async def current_utc_date_everywhere(session: AsyncSession) -> date:
    result = await session.execute(text("SELECT (now() AT TIME ZONE 'UTC')::date"))
    return result.scalar_one()


async def list_active_everywhere(session: AsyncSession) -> list[Job]:
    result = await session.execute(
        select(Job)
        .where(Job.state.in_(("waiting", "running", "stopped")))
        .order_by(Job.state, Job.run_at, Job.id)
    )
    return list(result.scalars().all())


async def delete_waiting_for_member(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
) -> int:
    result = await session.execute(
        delete(Job)
        .where(
            Job.organization_id == organization_id,
            Job.user_id == user_id,
            Job.state == "waiting",
        )
        .returning(Job.id)
    )
    return len(result.scalars().all())
