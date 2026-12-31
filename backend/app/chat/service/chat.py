import logging
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date
from typing import Any
from uuid import UUID

from app.chat.models import ActionKind, AgentAction, Message
from app.chat.repository import actions as actions_repo
from app.chat.repository import chat as chat_repo
from app.chat.repository.chat import MessageFilters
from app.chat.schemas import Source, Step
from app.chat.service import writing
from app.database import AsyncSession, after_commit
from app.errors import AppError
from app.events import service as events
from app.jobs import service as jobs
from app.organizations import service as orgs
from app.paging import check_cursor, cut_page
from app.posts.service import posts

logger = logging.getLogger(__name__)

REPLY_KIND = "agent.reply"
EMBED_KIND = "search.embed_message"


@dataclass(frozen=True)
class Said:
    message: Message
    failed: bool = False
    actions: list[AgentAction] = field(default_factory=list)
    sources: list[Source] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Turn:
    asked: list[Message]
    reply: Message


def _get_once_key(message_id: UUID) -> str:
    return f"reply:{message_id}"


async def _follow_up(session: AsyncSession, message: Message) -> None:
    organization_id, user_id = message.organization_id, message.user_id
    await jobs.add(
        session,
        EMBED_KIND,
        organization_id=organization_id,
        user_id=user_id,
        payload={"message_id": str(message.id)},
    )
    events.tell_person(session, organization_id, user_id, "message", message.id)


async def send(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    text: str,
    post_id: UUID | None,
    send_key: UUID | None,
) -> Said:
    if post_id is not None:
        await posts.get(session, organization_id, user_id, post_id)
    message = await chat_repo.add_sent(
        session, organization_id, user_id, text=text, post_id=post_id, send_key=send_key
    )
    if message is None:
        sent = await chat_repo.get_sent(session, organization_id, user_id, send_key)
        return (await _describe(session, organization_id, user_id, [sent]))[0]
    await _follow_up(session, message)
    await jobs.add(
        session,
        REPLY_KIND,
        organization_id=organization_id,
        user_id=user_id,
        payload={"message_id": str(message.id)},
        lock_key=f"person:{organization_id}:{user_id}",
        once_key=_get_once_key(message.id),
    )
    return Said(message)


def _read_found(
    saved: list[dict[str, str]], suggestions: list[str]
) -> tuple[list[Source], list[str]]:
    by_url = {source["url"]: Source.model_validate(source) for source in saved}
    return list(by_url.values()), [html for html in suggestions if html]


async def _describe(
    session: AsyncSession, organization_id: UUID, user_id: UUID, messages: Sequence[Message]
) -> list[Said]:
    waiting = [
        message.id for message in messages if message.role == "person" and message.reply_id is None
    ]
    stopped = await jobs.list_stopped(
        session, organization_id, [_get_once_key(message_id) for message_id in waiting]
    )
    actions: defaultdict[UUID | None, list[AgentAction]] = defaultdict(list)
    replies = [message.id for message in messages if message.role == "agent"]
    for action in await actions_repo.list_actions(session, organization_id, user_id, replies):
        actions[action.message_id].append(action)
    found = await chat_repo.list_found(session, organization_id, user_id, replies)
    return [
        Said(
            message,
            _get_once_key(message.id) in stopped,
            actions[message.id],
            *_read_found(*found.get(message.id, ([], []))),
        )
        for message in messages
    ]


async def list_page(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    offset_id: UUID | None = None,
    limit: int,
) -> tuple[list[Said], bool, UUID | None]:
    if offset_id is not None:
        check_cursor(await chat_repo.get_message(session, organization_id, user_id, offset_id))
    found = await chat_repo.list_messages(
        session, organization_id, user_id, before=offset_id, limit=limit
    )
    messages, has_more, next_offset_id = cut_page(found, limit, lambda message: message.id)
    said = await _describe(session, organization_id, user_id, messages)
    return said, has_more, next_offset_id


async def retry(
    session: AsyncSession, organization_id: UUID, user_id: UUID, message_id: UUID
) -> Said:
    message = await chat_repo.get_message(session, organization_id, user_id, message_id)
    if message is None or message.role != "person":
        raise AppError("MESSAGE_NOT_FOUND", "Message not found", 404)
    if message.reply_id is None and await jobs.restart(
        session, organization_id, _get_once_key(message_id)
    ):
        await chat_repo.set_refused(session, organization_id, user_id, [message_id], False)
        events.tell_person(session, organization_id, user_id, "message", message_id)
    return Said(message)


async def list_waiting(
    session: AsyncSession, organization_id: UUID, user_id: UUID
) -> list[Message]:
    return await chat_repo.list_waiting(session, organization_id, user_id)


async def list_turns(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    after: UUID | None,
    before: UUID | None,
    limit: int,
) -> list[Turn]:
    replies = await chat_repo.list_replies(
        session, organization_id, user_id, after=after, before=before, limit=limit
    )
    asked: defaultdict[UUID | None, list[Message]] = defaultdict(list)
    for message in await chat_repo.list_answered_by(
        session, organization_id, user_id, [reply.id for reply in replies]
    ):
        asked[message.reply_id].append(message)
    return [Turn(asked[reply.id], reply) for reply in replies]


async def save_reply(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    answers: Sequence[UUID],
    text: str,
    steps: Sequence[Step],
    run: str,
) -> Message:
    reply = await chat_repo.add_reply(
        session,
        organization_id,
        user_id,
        text=text,
        steps=[step.model_dump(mode="json") for step in steps],
    )
    await _follow_up(session, reply)
    await chat_repo.link_reply(session, organization_id, user_id, answers, reply.id)
    done = await actions_repo.list_actions_of_run(session, organization_id, user_id, run)
    await actions_repo.link_actions(
        session, organization_id, user_id, [action.id for action in done], reply.id
    )
    after_commit(session, lambda: writing.forget(organization_id, user_id))
    return reply


async def save_unasked(
    session: AsyncSession, organization_id: UUID, user_id: UUID, *, text: str, run: str
) -> Message:
    message = await chat_repo.add_reply(session, organization_id, user_id, text=text, steps=[])
    await _follow_up(session, message)
    done = await actions_repo.list_actions_of_run(session, organization_id, user_id, run)
    await actions_repo.link_actions(
        session, organization_id, user_id, [action.id for action in done], message.id
    )
    return message


async def list_unasked(
    session: AsyncSession, organization_id: UUID, user_id: UUID, *, limit: int
) -> list[Message]:
    return await chat_repo.list_unasked(session, organization_id, user_id, limit=limit)


async def mark_refused(
    session: AsyncSession, organization_id: UUID, user_id: UUID, message_ids: Sequence[UUID]
) -> None:
    await chat_repo.set_refused(session, organization_id, user_id, message_ids, True)


async def tell_failed(
    session: AsyncSession, organization_id: UUID, user_id: UUID, message_id: UUID
) -> None:
    after_commit(session, lambda: writing.forget(organization_id, user_id))
    events.tell_person(session, organization_id, user_id, "message", message_id)


async def add_action(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    key: str,
    kind: ActionKind,
    target_id: UUID,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
) -> None:
    if not await actions_repo.add_action(
        session,
        organization_id,
        user_id,
        key=key,
        kind=kind,
        target_id=target_id,
        before=before,
        after=after,
    ):
        raise AppError("ALREADY_DONE", "You already did exactly this for this message.", 409)


async def list_actions_of_run(
    session: AsyncSession, organization_id: UUID, user_id: UUID, run: str
) -> list[AgentAction]:
    return await actions_repo.list_actions_of_run(session, organization_id, user_id, run)


async def read_filters(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    from_day: date | None = None,
    to_day: date | None = None,
) -> MessageFilters:
    start, end = await orgs.read_days(session, organization_id, from_day, to_day)
    return MessageFilters(user_id=user_id, start=start, end=end)


async def list_between(
    session: AsyncSession, organization_id: UUID, filters: MessageFilters, *, limit: int
) -> list[Message]:
    return await chat_repo.list_between(session, organization_id, filters, limit=limit)


async def list_by_ids(
    session: AsyncSession, organization_id: UUID, user_id: UUID, message_ids: list[UUID]
) -> list[Message]:
    rows = {
        message.id: message
        for message in await chat_repo.list_by_ids(session, organization_id, user_id, message_ids)
    }
    return [rows[message_id] for message_id in message_ids if message_id in rows]
