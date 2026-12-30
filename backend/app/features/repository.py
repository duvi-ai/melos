from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.models import Feature


async def upsert_feature(
    session: AsyncSession,
    organization_id: UUID,
    *,
    name: str,
    name_key: str,
) -> Feature:
    result = await session.execute(
        insert(Feature)
        .values(id=uuid4(), organization_id=organization_id, name=name, name_key=name_key)
        .on_conflict_do_update(
            index_elements=["organization_id", "name_key"],
            set_={"updated_at": func.now()},
        )
        .returning(Feature)
    )
    return result.scalar_one()


async def list_features(
    session: AsyncSession,
    organization_id: UUID,
    *,
    limit: int,
) -> list[Feature]:
    result = await session.execute(
        select(Feature)
        .where(Feature.organization_id == organization_id)
        .order_by(Feature.updated_at.desc(), Feature.id.desc())
        .limit(limit)
    )
    return list(result.scalars().all())
