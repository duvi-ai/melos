from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import ColumnElement, exists, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import undefer

from app.chat.models import ActionKind, AgentAction, Message

SEARCH_WORDS = ("simple", "english")


@dataclass(frozen=True)
class MessageFilters:
    user_id: UUID
    start: datetime | None = None
    end: datetime | None = None


def _own(organization_id: UUID, user_id: UUID) -> list[ColumnElement[bool]]:
    return [Message.organization_id == organization_id, Message.user_id == user_id]


async def add_sent(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    text: str,
    post_id: UUID | None,
    send_key: UUID | None,
) -> Message | None:
    return await session.scalar(
        insert(Message)
        .values(
            organization_id=organization_id,
            user_id=user_id,
            role="person",
            text=text,
            post_id=post_id,
            send_key=send_key,
        )
        .on_conflict_do_nothing(
            index_elements=["organization_id", "user_id", "send_key"],
            index_where=Message.send_key.is_not(None),
        )
        .returning(Message)
    )


async def get_sent(
    session: AsyncSession, organization_id: UUID, user_id: UUID, send_key: UUID | None
) -> Message:
    return (
        await session.scalars(
            select(Message).where(*_own(organization_id, user_id), Message.send_key == send_key)
        )
    ).one()


async def add_reply(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    text: str,
    steps: list[dict[str, Any]],
) -> Message:
    message = Message(
        organization_id=organization_id,
        user_id=user_id,
        role="agent",
        text=text,
        steps=steps,
    )
    session.add(message)
    await session.flush()
    return message


async def get_message(
    session: AsyncSession, organization_id: UUID, user_id: UUID, message_id: UUID
) -> Message | None:
    return await session.scalar(
        select(Message).where(*_own(organization_id, user_id), Message.id == message_id)
    )


async def list_messages(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    before: UUID | None,
    limit: int,
) -> list[Message]:
    statement = (
        select(Message)
        .where(*_own(organization_id, user_id))
        .order_by(Message.id.desc())
        .limit(limit + 1)
    )
    if before is not None:
        statement = statement.where(Message.id < before)
    return list(await session.scalars(statement))


async def list_waiting(
    session: AsyncSession, organization_id: UUID, user_id: UUID
) -> list[Message]:
    result = await session.scalars(
        select(Message)
        .where(
            *_own(organization_id, user_id),
            Message.role == "person",
            Message.reply_id.is_(None),
            Message.refused.is_(False),
        )
        .order_by(Message.id)
    )
    return list(result)


async def list_replies(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    after: UUID | None,
    before: UUID | None,
    limit: int,
) -> list[Message]:
    statement = (
        select(Message)
        .options(undefer(Message.steps))
        .where(*_own(organization_id, user_id), Message.role == "agent")
        .order_by(Message.id.desc())
        .limit(limit)
    )
    if after is not None:
        statement = statement.where(Message.id > after)
    if before is not None:
        statement = statement.where(Message.id < before)
    return list(await session.scalars(statement))


async def list_answered_by(
    session: AsyncSession, organization_id: UUID, user_id: UUID, reply_ids: Sequence[UUID]
) -> list[Message]:
    result = await session.scalars(
        select(Message)
        .where(*_own(organization_id, user_id), Message.reply_id.in_(reply_ids))
        .order_by(Message.id)
    )
    return list(result)


async def link_reply(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    message_ids: Sequence[UUID],
    reply_id: UUID,
) -> None:
    await session.execute(
        update(Message)
        .where(*_own(organization_id, user_id), Message.id.in_(message_ids))
        .values(reply_id=reply_id, updated_at=func.now())
    )


async def set_refused(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    message_ids: Sequence[UUID],
    refused: bool,
) -> None:
    await session.execute(
        update(Message)
        .where(*_own(organization_id, user_id), Message.id.in_(message_ids))
        .values(refused=refused, updated_at=func.now())
    )


async def add_action(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    key: str,
    kind: ActionKind,
    target_id: UUID,
    before: dict[str, Any] | None,
    after: dict[str, Any] | None,
) -> bool:
    added = await session.scalar(
        insert(AgentAction)
        .values(
            organization_id=organization_id,
            user_id=user_id,
            key=key,
            kind=kind,
            target_id=target_id,
            before=before,
            after=after,
        )
        .on_conflict_do_nothing(index_elements=["key"])
        .returning(AgentAction.id)
    )
    return added is not None


async def list_actions_of_run(
    session: AsyncSession, organization_id: UUID, user_id: UUID, run: str
) -> list[AgentAction]:
    result = await session.scalars(
        select(AgentAction)
        .where(
            AgentAction.organization_id == organization_id,
            AgentAction.user_id == user_id,
            AgentAction.message_id.is_(None),
            AgentAction.key.startswith(run, autoescape=True),
        )
        .order_by(AgentAction.id)
    )
    return list(result)


async def link_actions(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    action_ids: Sequence[UUID],
    message_id: UUID,
) -> None:
    await session.execute(
        update(AgentAction)
        .where(
            AgentAction.organization_id == organization_id,
            AgentAction.user_id == user_id,
            AgentAction.id.in_(action_ids),
        )
        .values(message_id=message_id, updated_at=func.now())
    )


async def list_actions(
    session: AsyncSession, organization_id: UUID, user_id: UUID, message_ids: Sequence[UUID]
) -> list[AgentAction]:
    result = await session.scalars(
        select(AgentAction)
        .where(
            AgentAction.organization_id == organization_id,
            AgentAction.user_id == user_id,
            AgentAction.message_id.in_(message_ids),
        )
        .order_by(AgentAction.id)
    )
    return list(result)


async def list_by_ids(
    session: AsyncSession, organization_id: UUID, user_id: UUID, message_ids: Sequence[UUID]
) -> list[Message]:
    result = await session.scalars(
        select(Message).where(*_own(organization_id, user_id), Message.id.in_(message_ids))
    )
    return list(result)


def _filter(organization_id: UUID, filters: MessageFilters) -> list[ColumnElement[bool]]:
    conditions = _own(organization_id, filters.user_id)
    if filters.start is not None:
        conditions.append(Message.created_at >= filters.start)
    if filters.end is not None:
        conditions.append(Message.created_at < filters.end)
    return conditions


async def list_between(
    session: AsyncSession, organization_id: UUID, filters: MessageFilters, *, limit: int
) -> list[Message]:
    result = await session.scalars(
        select(Message)
        .where(*_filter(organization_id, filters))
        .order_by(Message.id.desc())
        .limit(limit)
    )
    return list(result)


async def rank_by_words(
    session: AsyncSession,
    organization_id: UUID,
    filters: MessageFilters,
    *,
    query: str,
    limit: int,
) -> list[UUID]:
    asks = [func.websearch_to_tsquery(words, query) for words in SEARCH_WORDS]
    rank = func.greatest(*(func.ts_rank_cd(Message.search, ask) for ask in asks))
    result = await session.scalars(
        select(Message.id)
        .where(
            *_filter(organization_id, filters),
            or_(*(Message.search.op("@@")(ask) for ask in asks)),
        )
        .order_by(rank.desc(), Message.id.desc())
        .limit(limit)
    )
    return list(result)


async def rank_by_meaning(
    session: AsyncSession,
    organization_id: UUID,
    filters: MessageFilters,
    *,
    vector: list[float],
    least: float,
    limit: int,
) -> list[UUID]:
    distance = Message.embedding.cosine_distance(vector)
    result = await session.scalars(
        select(Message.id)
        .where(
            *_filter(organization_id, filters),
            Message.embedding.is_not(None),
            distance <= 1 - least,
        )
        .order_by(distance, Message.id)
        .limit(limit)
    )
    return list(result)


async def get_unembedded(
    session: AsyncSession, organization_id: UUID, message_id: UUID
) -> Message | None:
    return await session.scalar(
        select(Message).where(
            Message.organization_id == organization_id,
            Message.id == message_id,
            Message.embedding.is_(None),
        )
    )


async def list_unembedded_everywhere(
    session: AsyncSession, *, after: UUID | None, limit: int
) -> list[Message]:
    statement = select(Message).where(Message.embedding.is_(None)).order_by(Message.id).limit(limit)
    if after is not None:
        statement = statement.where(Message.id > after)
    return list(await session.scalars(statement))


async def has_unembedded(
    session: AsyncSession, organization_id: UUID, *, older_than: timedelta
) -> bool:
    found = exists().where(
        Message.organization_id == organization_id,
        Message.embedding.is_(None),
        Message.created_at < func.now() - older_than,
    )
    return bool(await session.scalar(select(found)))


async def save_embedding(
    session: AsyncSession, organization_id: UUID, message_id: UUID, vector: list[float]
) -> bool:
    saved = await session.scalar(
        update(Message)
        .where(
            Message.organization_id == organization_id,
            Message.id == message_id,
            Message.embedding.is_(None),
        )
        .values(embedding=vector)
        .returning(Message.id)
    )
    return saved is not None


async def forget_embeddings_everywhere(session: AsyncSession) -> None:
    await session.execute(
        update(Message).where(Message.embedding.is_not(None)).values(embedding=None)
    )
