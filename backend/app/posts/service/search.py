from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from app.clients.embeddings import Vector
from app.database import AsyncSession
from app.posts.models import Post, PostVersion
from app.posts.repository import posts as posts_repo
from app.posts.repository.posts import PostFilters
from app.posts.service import posts


@dataclass(frozen=True)
class Unembedded:
    id: UUID
    organization_id: UUID
    version_id: UUID
    changed_at: datetime
    text: str


def _unembedded(post: Post, version: PostVersion) -> Unembedded:
    return Unembedded(
        id=post.id,
        organization_id=post.organization_id,
        version_id=version.id,
        changed_at=version.updated_at,
        text=version.text,
    )


async def rank_by_words(
    session: AsyncSession,
    organization_id: UUID,
    filters: PostFilters,
    *,
    query: str,
    limit: int,
) -> list[UUID]:
    return await posts_repo.rank_by_words(
        session, organization_id, filters, query=query, limit=limit
    )


async def rank_by_meaning(
    session: AsyncSession,
    organization_id: UUID,
    filters: PostFilters,
    *,
    vector: Vector,
    least: float,
    limit: int,
) -> list[UUID]:
    return await posts_repo.rank_by_meaning(
        session, organization_id, filters, vector=vector, least=least, limit=limit
    )


async def get_unembedded(
    session: AsyncSession, organization_id: UUID, post_id: UUID
) -> Unembedded | None:
    found = await posts_repo.get_unembedded(session, organization_id, post_id)
    return _unembedded(*found) if found else None


async def list_unembedded(
    session: AsyncSession, *, after: UUID | None, limit: int
) -> list[Unembedded]:
    found = await posts_repo.list_unembedded_everywhere(session, after=after, limit=limit)
    return [_unembedded(post, version) for post, version in found]


async def has_unembedded(
    session: AsyncSession, organization_id: UUID, *, older_than: timedelta
) -> bool:
    return await posts_repo.has_unembedded(session, organization_id, older_than=older_than)


async def save_embedding(session: AsyncSession, embedded: Unembedded, vector: Vector) -> bool:
    post = await posts_repo.lock_post(session, embedded.organization_id, embedded.id)
    if post is None:
        return False
    version = await posts.get_version(session, embedded.organization_id, post)
    if version is None or (version.id, version.updated_at) != (
        embedded.version_id,
        embedded.changed_at,
    ):
        return False
    await posts_repo.save_embedding(session, embedded.organization_id, embedded.id, vector)
    return True


async def forget_embeddings(session: AsyncSession) -> None:
    await posts_repo.forget_embeddings_everywhere(session)
