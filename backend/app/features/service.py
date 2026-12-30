from uuid import UUID

from app.database import AsyncSession
from app.errors import AppError
from app.features import repository as features_repo
from app.features.models import Feature

MAX_FEATURE_NAME_LENGTH = 60
MAX_FEATURES_LIST = 100


def normalize_name(name: str) -> str:
    return " ".join(name.strip().split())


def name_key(name: str) -> str:
    return normalize_name(name).lower()


async def find_or_create(
    session: AsyncSession,
    organization_id: UUID,
    name: str,
) -> Feature:
    cleaned = normalize_name(name)
    if not cleaned or len(cleaned) > MAX_FEATURE_NAME_LENGTH:
        raise AppError(
            "VALIDATION_FAILED",
            f"feature must be between 1 and {MAX_FEATURE_NAME_LENGTH} characters",
            422,
        )
    key = cleaned.lower()
    created = await features_repo.insert_if_missing(
        session,
        organization_id,
        name=cleaned,
        name_key=key,
    )
    if created is not None:
        return created
    existing = await features_repo.get_by_name_key(session, organization_id, key)
    if existing is None:
        raise RuntimeError("Feature disappeared after insert conflict")
    touched = await features_repo.touch_feature(session, organization_id, existing.id)
    return touched or existing


async def find_by_name(
    session: AsyncSession,
    organization_id: UUID,
    name: str,
) -> Feature | None:
    key = name_key(name)
    if not key:
        return None
    return await features_repo.get_by_name_key(session, organization_id, key)


async def get(session: AsyncSession, organization_id: UUID, feature_id: UUID) -> Feature:
    feature = await features_repo.get_by_id(session, organization_id, feature_id)
    if feature is None:
        raise AppError("FEATURE_NOT_FOUND", "Feature not found", 404)
    return feature


async def list_recent(
    session: AsyncSession,
    organization_id: UUID,
    *,
    limit: int = MAX_FEATURES_LIST,
) -> list[Feature]:
    bounded = max(1, min(limit, MAX_FEATURES_LIST))
    return await features_repo.list_features(session, organization_id, limit=bounded)
