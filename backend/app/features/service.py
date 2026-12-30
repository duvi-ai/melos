from uuid import UUID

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
