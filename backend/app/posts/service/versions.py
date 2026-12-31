from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Literal
from uuid import UUID

from app.database import AsyncSession
from app.errors import AppError
from app.events import service as events
from app.jobs import service as jobs
from app.paging import check_cursor, cut_page
from app.posts.models import EventKind, Maker, Post, PostEvent, PostVersion
from app.posts.repository import posts as posts_repo
from app.posts.repository import versions as versions_repo
from app.posts.service import posts
from app.posts.service.posts import OpenPost
from app.users.models import User

EMBED_KIND = "search.embed_post"
EMBED_AFTER = timedelta(minutes=1)
SITTING = timedelta(minutes=5)


@dataclass(frozen=True)
class Seen:
    version_id: UUID
    updated_at: datetime


@dataclass(frozen=True)
class HistoryEntry:
    id: UUID
    kind: Literal["version"] | EventKind
    created_at: datetime
    version_number: int | None
    text: str | None = None
    made_by: Maker | None = None
    request: str | None = None
    based_on: int | None = None
    is_restored: bool = False
    person: User | None = None
    from_day: date | None = None
    to_day: date | None = None


def see(version: PostVersion | None) -> Seen | None:
    return Seen(version.id, version.updated_at) if version else None


async def _make_current(
    session: AsyncSession,
    post: Post,
    version_id: UUID,
    text: str,
    *,
    by: Maker = "person",
    question: str | None = None,
    needs_answer: bool = False,
) -> None:
    has_text = bool(text.strip())
    state = post.state
    is_new_question = question is not None and question != post.question
    if state != "posted":
        state = "question" if needs_answer else "ready" if has_text else "planned"
    await posts_repo.update_post(
        session,
        post.organization_id,
        post.id,
        version_id=version_id,
        state=state,
        question=question,
        asked_at=datetime.now(UTC) if is_new_question else post.asked_at,
        edited_at=datetime.now(UTC) if by == "person" else post.edited_at,
        embedding=None,
    )
    await posts_repo.save_words(session, post.organization_id, post.id, topic=post.topic, text=text)
    if has_text:
        await jobs.push_back(
            session,
            EMBED_KIND,
            organization_id=post.organization_id,
            payload={"post_id": str(post.id)},
            run_at=datetime.now(UTC) + EMBED_AFTER,
            once_key=f"{EMBED_KIND}:{post.id}",
        )
    events.tell_organization(session, post.organization_id, "post", post.id)


async def _is_same_sitting(session: AsyncSession, post: Post, version: PostVersion) -> bool:
    return (
        version.made_by == "person"
        and await versions_repo.is_newer_than(session, post.organization_id, version.id, SITTING)
        and not await versions_repo.has_event_on(
            session, post.organization_id, post.id, version.number
        )
    )


async def _add_current(
    session: AsyncSession, post: Post, source: PostVersion | None, text: str
) -> None:
    last = await versions_repo.get_last_number(session, post.organization_id, post.id)
    added = await versions_repo.add_version(
        session,
        post.organization_id,
        post.id,
        number=last + 1,
        text=text,
        media_ids=source.media_ids if source else [],
        made_by="person",
        based_on=source.number if source else None,
    )
    await _make_current(session, post, added.id, text)


async def save_from_melos(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    post_id: UUID,
    text: str,
    *,
    request: str,
    based_on: Seen | None,
    question: str | None = None,
    needs_answer: bool = False,
    is_refused: bool = False,
) -> tuple[PostVersion, bool]:
    post = await posts.lock_own(session, organization_id, user_id, post_id)
    current = await posts.get_version(session, organization_id, post)
    source = (
        await versions_repo.get_version(session, organization_id, post_id, based_on.version_id)
        if based_on
        else None
    )
    is_current = based_on == see(current) and not is_refused
    added = await versions_repo.add_version(
        session,
        organization_id,
        post_id,
        number=await versions_repo.get_last_number(session, organization_id, post_id) + 1,
        text=text,
        media_ids=source.media_ids if source else [],
        made_by="melos",
        based_on=source.number if source else None,
        request=request,
    )
    if is_current:
        await _make_current(
            session,
            post,
            added.id,
            text,
            by="melos",
            question=question,
            needs_answer=needs_answer,
        )
    else:
        events.tell_organization(session, organization_id, "post", post_id)
    return added, is_current


async def list_posted(
    session: AsyncSession, organization_id: UUID, user_id: UUID, *, limit: int
) -> list[tuple[str, str | None]]:
    return await versions_repo.list_posted(session, organization_id, user_id, limit=limit)


async def save_text(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    post_id: UUID,
    text: str,
    *,
    based_on: Seen | None,
) -> OpenPost:
    post = await posts.lock_own(session, organization_id, user_id, post_id)
    current = await posts.get_version(session, organization_id, post)
    if text == (current.text if current else ""):
        return await posts.get(session, organization_id, user_id, post_id)
    if based_on != see(current):
        raise AppError("POST_CHANGED", "This post changed while you were editing", 409)

    if current is not None and await _is_same_sitting(session, post, current):
        await versions_repo.change_text(session, organization_id, current.id, text)
        await _make_current(session, post, current.id, text)
    else:
        await _add_current(session, post, current, text)
    return await posts.get(session, organization_id, user_id, post_id)


async def check_exists(
    session: AsyncSession, organization_id: UUID, post_id: UUID, number: int
) -> None:
    if number > await versions_repo.get_last_number(session, organization_id, post_id):
        raise AppError("VERSION_NOT_FOUND", "Version not found", 404)


async def get_number(
    session: AsyncSession, organization_id: UUID, post_id: UUID, version_id: UUID
) -> int | None:
    version = await versions_repo.get_version(session, organization_id, post_id, version_id)
    return version.number if version else None


async def has_text_of(session: AsyncSession, post: Post, version_id: UUID) -> bool:
    current = await posts.get_version(session, post.organization_id, post)
    version = await versions_repo.get_version(session, post.organization_id, post.id, version_id)
    return current is not None and version is not None and current.text == version.text


async def restore(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    post_id: UUID,
    version_id: UUID,
) -> OpenPost:
    post = await posts.lock_own(session, organization_id, user_id, post_id)
    old = await versions_repo.get_version(session, organization_id, post_id, version_id)
    if old is None:
        raise AppError("VERSION_NOT_FOUND", "Version not found", 404)
    if old.id != post.version_id:
        await _add_current(session, post, old, old.text)
    return await posts.get(session, organization_id, user_id, post_id)


def _to_day(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None


def _to_entry(
    row: PostVersion | PostEvent, texts: dict[int, str], people: dict[UUID, User]
) -> HistoryEntry:
    if isinstance(row, PostVersion):
        return HistoryEntry(
            id=row.id,
            kind="version",
            created_at=row.created_at,
            version_number=row.number,
            text=row.text,
            made_by=row.made_by,
            request=row.request,
            based_on=row.based_on,
            is_restored=row.based_on is not None and texts.get(row.based_on) == row.text,
        )
    return HistoryEntry(
        id=row.id,
        kind=row.kind,
        created_at=row.created_at,
        version_number=row.detail["version"],
        person=people.get(row.user_id) if row.user_id else None,
        from_day=_to_day(row.detail.get("from_day")),
        to_day=_to_day(row.detail.get("to_day")),
    )


async def list_history(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    post_id: UUID,
    *,
    offset_id: UUID | None = None,
    limit: int,
) -> tuple[list[HistoryEntry], bool, UUID | None]:
    opened = await posts.get(session, organization_id, user_id, post_id)
    if opened.post.user_id != user_id:
        raise AppError("NOT_YOUR_POST", "Only the author can do this", 403)
    cursor = None
    if offset_id is not None:
        cursor = check_cursor(
            await versions_repo.get_entry(session, organization_id, post_id, offset_id)
        )
    rows = await versions_repo.list_history(
        session, organization_id, post_id, cursor=cursor, limit=limit
    )
    sources = [row.based_on for row in rows if isinstance(row, PostVersion) and row.based_on]
    texts = await versions_repo.list_texts(session, organization_id, post_id, sources)
    people = await versions_repo.list_people(session, organization_id, post_id)
    return cut_page([_to_entry(row, texts, people) for row in rows], limit, lambda entry: entry.id)
