from uuid import UUID

from sqlalchemy import ARRAY, Text, bindparam, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.jobs.models import Job


async def list_by_keys(
    session: AsyncSession, organization_id: UUID, once_keys: list[str]
) -> list[Job]:
    result = await session.scalars(
        select(Job)
        .where(Job.organization_id == organization_id, Job.once_key.in_(once_keys))
        .execution_options(populate_existing=True)
    )
    return list(result)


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
