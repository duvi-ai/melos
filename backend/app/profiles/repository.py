from uuid import UUID

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.profiles.models import VoiceSample


async def list_samples(
    session: AsyncSession, organization_id: UUID, user_id: UUID
) -> list[VoiceSample]:
    result = await session.scalars(
        select(VoiceSample)
        .where(VoiceSample.organization_id == organization_id, VoiceSample.user_id == user_id)
        .order_by(VoiceSample.created_at, VoiceSample.id)
    )
    return list(result)


async def count_samples(session: AsyncSession, organization_id: UUID, user_id: UUID) -> int:
    result = await session.execute(
        select(func.count())
        .select_from(VoiceSample)
        .where(VoiceSample.organization_id == organization_id, VoiceSample.user_id == user_id)
    )
    return int(result.scalar_one())


async def add_sample(
    session: AsyncSession, organization_id: UUID, user_id: UUID, text: str
) -> VoiceSample:
    sample = VoiceSample(organization_id=organization_id, user_id=user_id, text=text)
    session.add(sample)
    await session.flush()
    return sample


async def update_sample(
    session: AsyncSession, organization_id: UUID, user_id: UUID, sample_id: UUID, text: str
) -> VoiceSample | None:
    result = await session.execute(
        update(VoiceSample)
        .where(
            VoiceSample.organization_id == organization_id,
            VoiceSample.user_id == user_id,
            VoiceSample.id == sample_id,
        )
        .values(text=text, updated_at=func.now())
        .returning(VoiceSample)
    )
    return result.scalar_one_or_none()


async def delete_sample(
    session: AsyncSession, organization_id: UUID, user_id: UUID, sample_id: UUID
) -> bool:
    result = await session.execute(
        delete(VoiceSample)
        .where(
            VoiceSample.organization_id == organization_id,
            VoiceSample.user_id == user_id,
            VoiceSample.id == sample_id,
        )
        .returning(VoiceSample.id)
    )
    return result.scalar_one_or_none() is not None
