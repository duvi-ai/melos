from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID

from app.clients.embeddings import Vector
from app.database import AsyncSession
from app.features import service as features
from app.features.models import Feature
from app.organizations import service as orgs
from app.updates import repository as updates_repo
from app.updates.models import Update
from app.updates.repository import UpdateFilters, UpdateRow


@dataclass(frozen=True)
class Unembedded:
    id: UUID
    organization_id: UUID
    feature: str
    headline: str
    detail: str


def _unembedded(update: Update, feature: Feature) -> Unembedded:
    return Unembedded(
        id=update.id,
        organization_id=update.organization_id,
        feature=feature.name,
        headline=update.headline,
        detail=update.detail,
    )


async def rank_by_words(
    session: AsyncSession,
    organization_id: UUID,
    filters: UpdateFilters,
    *,
    query: str,
    limit: int,
) -> list[UUID]:
    return await updates_repo.rank_by_words(
        session, organization_id, filters, query=query, limit=limit
    )


async def rank_by_meaning(
    session: AsyncSession,
    organization_id: UUID,
    filters: UpdateFilters,
    *,
    vector: Vector,
    least: float,
    limit: int,
) -> list[UUID]:
    return await updates_repo.rank_by_meaning(
        session, organization_id, filters, vector=vector, least=least, limit=limit
    )


async def list_near(
    session: AsyncSession,
    organization_id: UUID,
    update_id: UUID,
    *,
    enough: int,
    limit: int,
) -> list[tuple[UpdateRow, float, list[str]]]:
    return await updates_repo.list_near(
        session, organization_id, update_id, enough=enough, limit=limit
    )


async def get_unembedded(
    session: AsyncSession, organization_id: UUID, update_id: UUID
) -> Unembedded | None:
    found = await updates_repo.get_unembedded(session, organization_id, update_id)
    return _unembedded(*found) if found else None


async def list_unembedded(
    session: AsyncSession, *, after: UUID | None, limit: int
) -> list[Unembedded]:
    found = await updates_repo.list_unembedded_everywhere(session, after=after, limit=limit)
    return [_unembedded(update, feature) for update, feature in found]


async def has_unembedded(
    session: AsyncSession, organization_id: UUID, *, older_than: timedelta
) -> bool:
    return await updates_repo.has_unembedded(session, organization_id, older_than=older_than)


async def save_embedding(
    session: AsyncSession, organization_id: UUID, update_id: UUID, vector: Vector
) -> bool:
    feature_id = await updates_repo.save_embedding(session, organization_id, update_id, vector)
    if feature_id is None:
        return False
    await orgs.move_average(session, organization_id, vector, 1)
    await features.move_average(session, organization_id, feature_id, vector, 1)
    return True


async def forget_embeddings(session: AsyncSession) -> None:
    await updates_repo.forget_embeddings_everywhere(session)
    await orgs.forget_averages(session)
    await features.forget_averages(session)
