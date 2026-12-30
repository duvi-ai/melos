from datetime import timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import delete, func, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.models import ModelCall


async def add_call(session: AsyncSession, organization_id: UUID, **values: Any) -> None:
    await session.execute(insert(ModelCall).values(organization_id=organization_id, **values))


async def get_last_call(session: AsyncSession, organization_id: UUID) -> ModelCall | None:
    return await session.scalar(
        select(ModelCall)
        .where(ModelCall.organization_id == organization_id)
        .order_by(ModelCall.created_at.desc())
        .limit(1)
    )


async def delete_calls_before_everywhere(session: AsyncSession, age: timedelta) -> None:
    await session.execute(delete(ModelCall).where(ModelCall.created_at < func.now() - age))
