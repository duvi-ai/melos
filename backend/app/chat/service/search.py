from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID

from app.chat.models import Message
from app.chat.repository import chat as chat_repo
from app.chat.repository.chat import MessageFilters
from app.clients.embeddings import Vector
from app.database import AsyncSession


@dataclass(frozen=True)
class Unembedded:
    id: UUID
    organization_id: UUID
    text: str


def _unembedded(message: Message) -> Unembedded:
    return Unembedded(id=message.id, organization_id=message.organization_id, text=message.text)


async def rank_by_words(
    session: AsyncSession,
    organization_id: UUID,
    filters: MessageFilters,
    *,
    query: str,
    limit: int,
) -> list[UUID]:
    return await chat_repo.rank_by_words(
        session, organization_id, filters, query=query, limit=limit
    )


async def rank_by_meaning(
    session: AsyncSession,
    organization_id: UUID,
    filters: MessageFilters,
    *,
    vector: Vector,
    least: float,
    limit: int,
) -> list[UUID]:
    return await chat_repo.rank_by_meaning(
        session, organization_id, filters, vector=vector, least=least, limit=limit
    )


async def get_unembedded(
    session: AsyncSession, organization_id: UUID, message_id: UUID
) -> Unembedded | None:
    found = await chat_repo.get_unembedded(session, organization_id, message_id)
    return _unembedded(found) if found else None


async def list_unembedded(
    session: AsyncSession, *, after: UUID | None, limit: int
) -> list[Unembedded]:
    found = await chat_repo.list_unembedded_everywhere(session, after=after, limit=limit)
    return [_unembedded(message) for message in found]


async def has_unembedded(
    session: AsyncSession, organization_id: UUID, *, older_than: timedelta
) -> bool:
    return await chat_repo.has_unembedded(session, organization_id, older_than=older_than)


async def save_embedding(session: AsyncSession, embedded: Unembedded, vector: Vector) -> bool:
    return await chat_repo.save_embedding(session, embedded.organization_id, embedded.id, vector)


async def forget_embeddings(session: AsyncSession) -> None:
    await chat_repo.forget_embeddings_everywhere(session)
