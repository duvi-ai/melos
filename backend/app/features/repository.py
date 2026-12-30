from uuid import UUID, uuid4

from sqlalchemy import func, select, update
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


async def lock_average(
    session: AsyncSession, organization_id: UUID, feature_id: UUID
) -> tuple[list[float] | None, int] | None:
    result = await session.execute(
        select(Feature.embedding_average, Feature.embedding_count)
        .where(Feature.organization_id == organization_id, Feature.id == feature_id)
        .with_for_update(key_share=True)
    )
    row = result.one_or_none()
    return (row[0], row[1]) if row else None


async def save_average(
    session: AsyncSession,
    organization_id: UUID,
    feature_id: UUID,
    *,
    average: list[float] | None,
    count: int,
) -> None:
    await session.execute(
        update(Feature)
        .where(Feature.organization_id == organization_id, Feature.id == feature_id)
        .values(embedding_average=average, embedding_count=count, updated_at=Feature.updated_at)
    )


async def forget_averages_everywhere(session: AsyncSession) -> None:
    await session.execute(
        update(Feature)
        .where(Feature.embedding_count > 0)
        .values(embedding_average=None, embedding_count=0, updated_at=Feature.updated_at)
    )
