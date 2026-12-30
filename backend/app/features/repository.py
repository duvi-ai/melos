from uuid import UUID, uuid4

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.models import Feature


async def get_by_name_key(
    session: AsyncSession,
    organization_id: UUID,
    name_key: str,
) -> Feature | None:
    result = await session.execute(
        select(Feature).where(
            Feature.organization_id == organization_id,
            Feature.name_key == name_key,
        )
    )
    return result.scalar_one_or_none()


async def get_by_id(
    session: AsyncSession,
    organization_id: UUID,
    feature_id: UUID,
) -> Feature | None:
    result = await session.execute(
        select(Feature).where(
            Feature.organization_id == organization_id,
            Feature.id == feature_id,
        )
    )
    return result.scalar_one_or_none()


async def insert_if_missing(
    session: AsyncSession,
    organization_id: UUID,
    *,
    name: str,
    name_key: str,
) -> Feature | None:
    statement = (
        insert(Feature)
        .values(
            id=uuid4(),
            organization_id=organization_id,
            name=name,
            name_key=name_key,
        )
        .on_conflict_do_nothing(index_elements=["organization_id", "name_key"])
        .returning(Feature)
    )
    return (await session.execute(statement)).scalar_one_or_none()


async def touch_feature(
    session: AsyncSession,
    organization_id: UUID,
    feature_id: UUID,
) -> Feature | None:
    result = await session.execute(
        update(Feature)
        .where(
            Feature.organization_id == organization_id,
            Feature.id == feature_id,
        )
        .values(updated_at=func.now())
        .returning(Feature)
    )
    return result.scalar_one_or_none()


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
