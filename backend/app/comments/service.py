from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from app.chat import service_actions as actions
from app.chat.models import AgentAction
from app.comments import repository as comments_repo
from app.comments import service_requests as requests
from app.comments.models import Comment, ReactionKind
from app.comments.repository import CommentRow
from app.database import AsyncSession
from app.errors import AppError
from app.events import service as events
from app.paging import check_cursor, cut_page
from app.posts import service as posts
from app.posts import service_versions as versions
from app.users.models import User

MOST_REPLIES = 100


@dataclass(frozen=True)
class Reaction:
    kind: ReactionKind
    people: list[User]


@dataclass(frozen=True)
class Said:
    comment: Comment
    author: User
    reactions: list[Reaction]
    change: AgentAction | None


@dataclass(frozen=True)
class Thread:
    first: Said
    replies: list[Said]


async def _get(
    session: AsyncSession, organization_id: UUID, user_id: UUID, comment_id: UUID
) -> CommentRow:
    row = await comments_repo.get_comment(session, organization_id, comment_id)
    if row is None:
        raise AppError("COMMENT_NOT_FOUND", "Comment not found", 404)
    await posts.get(session, organization_id, user_id, row[0].post_id)
    return row


async def _get_own(
    session: AsyncSession, organization_id: UUID, user_id: UUID, comment_id: UUID
) -> Comment:
    comment, _ = await _get(session, organization_id, user_id, comment_id)
    if comment.user_id != user_id:
        raise AppError("FORBIDDEN", "Only the person who wrote a comment can change it", 403)
    return comment


async def _list_changes(
    session: AsyncSession, organization_id: UUID, user_id: UUID, rows: Sequence[CommentRow]
) -> dict[UUID, AgentAction]:
    numbers = {
        comment.id: comment.version_number
        for comment, _ in rows
        if comment.made_by == "melos" and comment.version_number is not None
    }
    if not numbers:
        return {}
    changes = await actions.list_changes(
        session, organization_id, user_id, rows[0][0].post_id, list(numbers.values())
    )
    return {id: changes[number] for id, number in numbers.items() if number in changes}


async def _describe(
    session: AsyncSession, organization_id: UUID, user_id: UUID, rows: Sequence[CommentRow]
) -> list[Said]:
    changes = await _list_changes(session, organization_id, user_id, rows)
    people: defaultdict[UUID, defaultdict[ReactionKind, list[User]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for comment_id, kind, person in await comments_repo.list_reactions(
        session, organization_id, [comment.id for comment, _ in rows]
    ):
        people[comment_id][kind].append(person)
    return [
        Said(
            comment,
            author,
            [Reaction(kind, reacted) for kind, reacted in people[comment.id].items()],
            changes.get(comment.id),
        )
        for comment, author in rows
    ]


async def _read_threads(
    session: AsyncSession, organization_id: UUID, user_id: UUID, firsts: Sequence[CommentRow]
) -> list[Thread]:
    replies = await comments_repo.list_replies(
        session, organization_id, [comment.id for comment, _ in firsts]
    )
    said = await _describe(session, organization_id, user_id, [*firsts, *replies])
    by_thread: defaultdict[UUID | None, list[Said]] = defaultdict(list)
    for reply in said[len(firsts) :]:
        by_thread[reply.comment.parent_id].append(reply)
    return [Thread(first, by_thread[first.comment.id]) for first in said[: len(firsts)]]


async def _read_thread(
    session: AsyncSession, organization_id: UUID, user_id: UUID, comment_id: UUID
) -> Thread:
    comment, _ = await _get(session, organization_id, user_id, comment_id)
    first = await _get(session, organization_id, user_id, comment.parent_id or comment.id)
    return (await _read_threads(session, organization_id, user_id, [first]))[0]


async def add(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    post_id: UUID,
    *,
    text: str,
    version_number: int | None,
    quote: str | None,
    quote_start: int | None,
) -> Thread:
    await posts.check_exists(session, organization_id, post_id)
    if version_number is not None:
        await versions.check_exists(session, organization_id, post_id, version_number)
    comment_id = await comments_repo.add_comment(
        session,
        organization_id,
        post_id,
        user_id,
        text=text,
        version_number=version_number,
        quote=quote,
        quote_start=quote_start,
    )
    await requests.ask(
        session,
        organization_id,
        user_id,
        post_id,
        thread_id=comment_id,
        comment_id=comment_id,
        text=text,
    )
    events.tell_organization(session, organization_id, "comment", post_id)
    return await _read_thread(session, organization_id, user_id, comment_id)


async def reply(
    session: AsyncSession, organization_id: UUID, user_id: UUID, comment_id: UUID, *, text: str
) -> Thread:
    comment, _ = await _get(session, organization_id, user_id, comment_id)
    thread_id = comment.parent_id or comment.id
    if not await comments_repo.keep_comment(session, organization_id, thread_id):
        raise AppError("COMMENT_NOT_FOUND", "Comment not found", 404)
    if await comments_repo.count_replies(session, organization_id, thread_id) >= MOST_REPLIES:
        raise AppError(
            "TOO_MANY_REPLIES", f"A comment takes {MOST_REPLIES} replies. Start a new one", 409
        )
    reply_id = await comments_repo.add_comment(
        session, organization_id, comment.post_id, user_id, parent_id=thread_id, text=text
    )
    await requests.ask(
        session,
        organization_id,
        user_id,
        comment.post_id,
        thread_id=thread_id,
        comment_id=reply_id,
        text=text,
    )
    first, _ = await _get(session, organization_id, user_id, thread_id)
    if first.done_at is not None:
        await comments_repo.set_done(
            session, organization_id, thread_id, done_at=None, done_by=None
        )
    events.tell_organization(session, organization_id, "comment", comment.post_id)
    return await _read_thread(session, organization_id, user_id, thread_id)


async def change_text(
    session: AsyncSession, organization_id: UUID, user_id: UUID, comment_id: UUID, *, text: str
) -> Thread:
    comment = await _get_own(session, organization_id, user_id, comment_id)
    if comment.made_by == "melos":
        raise AppError("FORBIDDEN", "Nobody can change what Melos said", 403)
    if comment.text != text:
        await comments_repo.set_text(
            session, organization_id, comment_id, text=text, edited_at=datetime.now(UTC)
        )
        events.tell_organization(session, organization_id, "comment", comment.post_id)
    return await _read_thread(session, organization_id, user_id, comment_id)


async def react(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    comment_id: UUID,
    kind: ReactionKind,
) -> Thread:
    comment, _ = await _get(session, organization_id, user_id, comment_id)
    if not await comments_repo.keep_comment(session, organization_id, comment_id):
        raise AppError("COMMENT_NOT_FOUND", "Comment not found", 404)
    if await comments_repo.add_reaction(session, organization_id, comment_id, user_id, kind):
        events.tell_organization(session, organization_id, "comment", comment.post_id)
    return await _read_thread(session, organization_id, user_id, comment_id)


async def take_back_reaction(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    comment_id: UUID,
    kind: ReactionKind,
) -> Thread:
    comment, _ = await _get(session, organization_id, user_id, comment_id)
    if await comments_repo.delete_reaction(session, organization_id, comment_id, user_id, kind):
        events.tell_organization(session, organization_id, "comment", comment.post_id)
    return await _read_thread(session, organization_id, user_id, comment_id)


async def list_page(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    post_id: UUID,
    *,
    offset_id: UUID | None = None,
    limit: int,
) -> tuple[list[Thread], bool, UUID | None]:
    await posts.get(session, organization_id, user_id, post_id)
    cursor = None
    if offset_id is not None:
        cursor = check_cursor(
            await comments_repo.get_thread(session, organization_id, post_id, offset_id)
        )
    found = await comments_repo.list_threads(
        session, organization_id, post_id, cursor=cursor, limit=limit
    )
    rows, has_more, next_offset_id = cut_page(found, limit, lambda row: row[0].id)
    threads = await _read_threads(session, organization_id, user_id, rows)
    return threads, has_more, next_offset_id


async def _settle(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    comment_id: UUID,
    *,
    done: bool,
) -> Thread:
    comment, _ = await _get(session, organization_id, user_id, comment_id)
    if comment.parent_id is not None:
        raise AppError("COMMENT_NOT_FOUND", "Only the first comment can be done", 404)
    post = await posts.lock_own(session, organization_id, user_id, comment.post_id)
    comment, _ = await _get(session, organization_id, user_id, comment_id)
    if (comment.done_at is not None) != done:
        await comments_repo.set_done(
            session,
            organization_id,
            comment_id,
            done_at=datetime.now(UTC) if done else None,
            done_by=user_id if done else None,
        )
        if done:
            await posts.add_event(session, post, user_id, "comment_done")
        events.tell_organization(session, organization_id, "comment", post.id)
    return await _read_thread(session, organization_id, user_id, comment_id)


async def mark_done(
    session: AsyncSession, organization_id: UUID, user_id: UUID, comment_id: UUID
) -> Thread:
    return await _settle(session, organization_id, user_id, comment_id, done=True)


async def reopen(
    session: AsyncSession, organization_id: UUID, user_id: UUID, comment_id: UUID
) -> Thread:
    return await _settle(session, organization_id, user_id, comment_id, done=False)


async def delete(
    session: AsyncSession, organization_id: UUID, user_id: UUID, comment_id: UUID
) -> None:
    comment = await _get_own(session, organization_id, user_id, comment_id)
    await comments_repo.delete_comment(session, organization_id, comment_id)
    events.tell_organization(session, organization_id, "comment", comment.post_id)
