from uuid import UUID

from app.clients import embeddings
from app.clients.embeddings import Vector
from app.database import AsyncSession
from app.features import repository as features_repo
from app.features.models import Feature

MOST_FEATURES = 100


def _tidy(name: str) -> str:
    return " ".join(name.split())


def get_name_key(name: str) -> str:
    return _tidy(name).lower()


async def find_or_create(session: AsyncSession, organization_id: UUID, name: str) -> Feature:
    return await features_repo.upsert_feature(
        session,
        organization_id,
        name=_tidy(name),
        name_key=get_name_key(name),
    )


async def list_recent(session: AsyncSession, organization_id: UUID) -> list[Feature]:
    return await features_repo.list_features(session, organization_id, limit=MOST_FEATURES)


async def move_average(
    session: AsyncSession, organization_id: UUID, feature_id: UUID, vector: Vector, step: int
) -> None:
    found = await features_repo.lock_average(session, organization_id, feature_id)
    if found is None:
        return
    average, count = embeddings.move_average(*found, vector, step)
    await features_repo.save_average(
        session, organization_id, feature_id, average=average, count=count
    )


async def forget_averages(session: AsyncSession) -> None:
    await features_repo.forget_averages_everywhere(session)
