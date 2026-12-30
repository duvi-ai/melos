from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Literal
from uuid import UUID

from app.database import AsyncSession
from app.errors import AppError
from app.events import service as events
from app.jobs import service as jobs
from app.paging import check_cursor, cut_page
from app.posts import repository as posts_repo
from app.posts import repository_versions as versions_repo
from app.posts import service as posts
from app.posts.models import EventKind, Maker, Post, PostEvent, PostVersion
from app.posts.service import OpenPost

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
    user_id: UUID | None = None
    from_day: date | None = None
    to_day: date | None = None


async def _make_current(session: AsyncSession, post: Post, version_id: UUID, text: str) -> None:
    has_text = bool(text.strip())
    state = post.state
    if state != "posted":
        state = "ready" if has_text else "planned"
    await posts_repo.update_post(
        session,
        post.organization_id,
        post.id,
        version_id=version_id,
        state=state,
        question=None,
        edited_at=datetime.now(UTC),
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
    if based_on != (Seen(current.id, current.updated_at) if current else None):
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


def _to_entry(row: PostVersion | PostEvent) -> HistoryEntry:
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
        )
    return HistoryEntry(
        id=row.id,
        kind=row.kind,
        created_at=row.created_at,
        version_number=row.detail["version"],
        user_id=row.user_id,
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
    return cut_page([_to_entry(row) for row in rows], limit, lambda entry: entry.id)
