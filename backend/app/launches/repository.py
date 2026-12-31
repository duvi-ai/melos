from datetime import date
from typing import Any
from uuid import UUID

from sqlalchemy import delete, select, tuple_, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.launches.models import Launch


async def add_launch(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    name: str,
    day: date,
    facts: str,
) -> Launch:
    launch = Launch(
        organization_id=organization_id, created_by=user_id, name=name, day=day, facts=facts
    )
    session.add(launch)
    await session.flush()
    return launch


async def get_launch(
    session: AsyncSession, organization_id: UUID, launch_id: UUID
) -> Launch | None:
    return await session.scalar(
        select(Launch)
        .where(Launch.organization_id == organization_id, Launch.id == launch_id)
        .execution_options(populate_existing=True)
    )


async def lock_launch(
    session: AsyncSession, organization_id: UUID, launch_id: UUID
) -> Launch | None:
    return await session.scalar(
        select(Launch)
        .where(Launch.organization_id == organization_id, Launch.id == launch_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )


async def list_launches(
    session: AsyncSession, organization_id: UUID, *, cursor: Launch | None, limit: int
) -> list[Launch]:
    statement = select(Launch).where(Launch.organization_id == organization_id)
    if cursor is not None:
        statement = statement.where(tuple_(Launch.day, Launch.id) < tuple_(cursor.day, cursor.id))
    result = await session.scalars(
        statement.order_by(Launch.day.desc(), Launch.id.desc()).limit(limit + 1)
    )
    return list(result)


async def update_launch(
    session: AsyncSession, organization_id: UUID, launch_id: UUID, **values: Any
) -> None:
    await session.execute(
        update(Launch)
        .where(Launch.organization_id == organization_id, Launch.id == launch_id)
        .values(**values)
        .execution_options(synchronize_session=False)
    )


async def delete_launch(session: AsyncSession, organization_id: UUID, launch_id: UUID) -> None:
    await session.execute(
        delete(Launch)
        .where(Launch.organization_id == organization_id, Launch.id == launch_id)
        .execution_options(synchronize_session=False)
    )
