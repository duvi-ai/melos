from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from typing import Literal
from uuid import UUID

from app.database import AsyncSession
from app.errors import AppError
from app.events import service as events
from app.features.models import Feature
from app.jobs import service as jobs
from app.paging import check_cursor, cut_page
from app.posts.models import EventKind, Post, PostState, PostVersion
from app.posts.repository import posts as posts_repo
from app.posts.repository import versions as versions_repo
from app.posts.repository.posts import PostFilters, PostRow
from app.updates.models import Update
from app.users import service as users
from app.users.models import User

DRAFT_KIND = "agent.draft"
BOOKED_KIND = "agent.booked"
MOST_CHARACTERS = 3000
MOST_DAYS = 42


@dataclass(frozen=True)
class OpenPost:
    post: Post
    person: User
    feature: Feature | None
    version: PostVersion | None
    updates: list[Update]
    is_writing: bool
    comment_count: int


def count_characters(text: str) -> int:
    return len(text.encode("utf-16-le")) // 2


def read_filters(
    user_id: UUID,
    *,
    user_ids: list[UUID] | None = None,
    team_id: UUID | None = None,
    state: PostState | Literal["deleted"] | None = None,
    first_day: date | None = None,
    last_day: date | None = None,
) -> PostFilters:
    filters = PostFilters(
        user_ids=user_ids,
        team_id=team_id,
        state=state if state != "deleted" else None,
        deleted_of=user_id if state == "deleted" else None,
    )
    if first_day is None and last_day is None:
        return filters
    if first_day is None or last_day is None:
        raise AppError("VALIDATION_FAILED", "Give both the first day and the last", 422)
    if first_day > last_day:
        raise AppError("VALIDATION_FAILED", "The first day is after the last", 422)
    if (last_day - first_day).days >= MOST_DAYS:
        raise AppError("VALIDATION_FAILED", "Ask for 6 weeks at most", 422)
    return replace(filters, first_day=first_day, last_day=last_day)


async def list_page(
    session: AsyncSession,
    organization_id: UUID,
    filters: PostFilters,
    *,
    offset_id: UUID | None = None,
    limit: int,
) -> tuple[list[PostRow], bool, UUID | None]:
    if filters.first_day is not None:
        if offset_id is not None:
            raise AppError("VALIDATION_FAILED", "A range of days has one page", 422)
        return await posts_repo.list_days(session, organization_id, filters), False, None
    cursor = None
    if offset_id is not None:
        cursor, _, _ = check_cursor(await posts_repo.get_post(session, organization_id, offset_id))
    rows = await posts_repo.list_posts(
        session, organization_id, filters, cursor=cursor, limit=limit
    )
    return cut_page(rows, limit, lambda row: row[0].id)


async def list_by_ids(
    session: AsyncSession, organization_id: UUID, post_ids: list[UUID]
) -> list[PostRow]:
    rows = {
        row[0].id: row for row in await posts_repo.list_by_ids(session, organization_id, post_ids)
    }
    return [rows[post_id] for post_id in post_ids if post_id in rows]


async def list_using(
    session: AsyncSession, organization_id: UUID, update_ids: Sequence[UUID]
) -> dict[UUID, list[Post]]:
    using: dict[UUID, list[Post]] = {update_id: [] for update_id in update_ids}
    if using:
        for update_id, post in await posts_repo.list_using(session, organization_id, update_ids):
            using[update_id].append(post)
    return using


async def get_version(
    session: AsyncSession, organization_id: UUID, post: Post
) -> PostVersion | None:
    if post.version_id is None:
        return None
    return await versions_repo.get_version(session, organization_id, post.id, post.version_id)


def get_lock_key(post_id: UUID) -> str:
    return f"post:{post_id}"


async def list_writing(
    session: AsyncSession, organization_id: UUID, post_ids: Sequence[UUID]
) -> set[UUID]:
    keys = {get_lock_key(post_id): post_id for post_id in post_ids}
    active = await jobs.list_active_locks(session, organization_id, DRAFT_KIND, list(keys))
    return {keys[key] for key in active}


async def count_comments(
    session: AsyncSession, organization_id: UUID, post_ids: Sequence[UUID]
) -> dict[UUID, int]:
    counts = await posts_repo.count_threads(session, organization_id, post_ids) if post_ids else {}
    return {post_id: counts.get(post_id, 0) for post_id in post_ids}


async def add_updates(
    session: AsyncSession, organization_id: UUID, post_id: UUID, update_ids: Sequence[UUID]
) -> None:
    known = {
        update.id for update in await posts_repo.list_updates(session, organization_id, post_id)
    }
    added = [update_id for update_id in dict.fromkeys(update_ids) if update_id not in known]
    if added:
        await _choose_feature(session, organization_id, added)
        await posts_repo.add_updates(session, organization_id, post_id, added)


async def get(
    session: AsyncSession, organization_id: UUID, user_id: UUID, post_id: UUID
) -> OpenPost:
    row = await posts_repo.get_post(session, organization_id, post_id)
    if row is None or (row[0].deleted_at is not None and row[0].user_id != user_id):
        raise AppError("POST_NOT_FOUND", "Post not found", 404)
    post, person, feature = row
    return OpenPost(
        post=post,
        person=person,
        feature=feature,
        version=await get_version(session, organization_id, post),
        updates=await posts_repo.list_updates(session, organization_id, post_id),
        is_writing=post_id in await list_writing(session, organization_id, [post_id]),
        comment_count=(await count_comments(session, organization_id, [post_id]))[post_id],
    )


async def check_exists(session: AsyncSession, organization_id: UUID, post_id: UUID) -> None:
    row = await posts_repo.get_post(session, organization_id, post_id)
    if row is None or row[0].deleted_at is not None:
        raise AppError("POST_NOT_FOUND", "Post not found", 404)


async def lock_own(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    post_id: UUID,
    *,
    deleted: bool = False,
) -> Post:
    post = await posts_repo.lock_post(session, organization_id, post_id)
    is_own = post is not None and post.user_id == user_id
    if post is None or (post.deleted_at is not None and not (is_own and deleted)):
        raise AppError("POST_NOT_FOUND", "Post not found", 404)
    if not is_own:
        raise AppError("NOT_YOUR_POST", "Only the author can do this", 403)
    return post


async def add_event(
    session: AsyncSession,
    post: Post,
    user_id: UUID,
    kind: EventKind,
    **detail: str | None,
) -> None:
    version = await get_version(session, post.organization_id, post)
    await versions_repo.add_event(
        session,
        post.organization_id,
        post.id,
        user_id,
        kind,
        {"version": version.number if version else None, **detail},
    )


async def _check_day(session: AsyncSession, user_id: UUID, day: date) -> None:
    if day < await users.read_today(session, user_id):
        raise AppError("VALIDATION_FAILED", "Choose today or a later day", 422)


async def _tell_booked(session: AsyncSession, post: Post, day: date | None) -> None:
    if day is not None and post.feature_id is not None:
        await jobs.add(
            session,
            BOOKED_KIND,
            organization_id=post.organization_id,
            payload={"post_id": str(post.id)},
        )


async def record_move(
    session: AsyncSession, post: Post, day: date | None, *, by: UUID | None = None
) -> None:
    if day is not None:
        await _check_day(session, post.user_id, day)
    await add_event(
        session,
        post,
        by or post.user_id,
        "moved",
        from_day=post.day.isoformat() if post.day else None,
        to_day=day.isoformat() if day else None,
    )
    await _tell_booked(session, post, day)


async def _choose_feature(
    session: AsyncSession, organization_id: UUID, update_ids: Sequence[UUID]
) -> UUID | None:
    feature_ids = await posts_repo.list_feature_ids(session, organization_id, update_ids)
    if len(feature_ids) != len(update_ids):
        raise AppError("UPDATE_NOT_FOUND", "Update not found", 404)
    return Counter(feature_ids).most_common(1)[0][0] if feature_ids else None


async def create(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    topic: str = "",
    angle: str = "",
    day: date | None = None,
    day_reason: str = "",
    update_ids: Sequence[UUID] = (),
    launch_id: UUID | None = None,
    by: UUID | None = None,
) -> OpenPost:
    if day is not None:
        await _check_day(session, user_id, day)
    used = list(dict.fromkeys(update_ids))
    post = await posts_repo.add_post(
        session,
        organization_id,
        user_id,
        topic=topic,
        angle=angle,
        day=day,
        day_reason=day_reason,
        feature_id=await _choose_feature(session, organization_id, used),
        launch_id=launch_id,
    )
    if used:
        await posts_repo.add_updates(session, organization_id, post.id, used)
    await posts_repo.save_words(session, organization_id, post.id, topic=topic, text="")
    to_day = day.isoformat() if day else None
    await add_event(session, post, by or user_id, "planned", to_day=to_day)
    await _tell_booked(session, post, day)
    events.tell_organization(session, organization_id, "post", post.id)
    return await get(session, organization_id, user_id, post.id)


async def change(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    post_id: UUID,
    changes: dict[str, object],
) -> OpenPost:
    post = await lock_own(session, organization_id, user_id, post_id)
    values: dict[str, object] = {}
    topic = changes.get("topic", post.topic)
    if isinstance(topic, str) and topic != post.topic:
        values["topic"] = topic
        version = await get_version(session, organization_id, post)
        await posts_repo.save_words(
            session, organization_id, post_id, topic=topic, text=version.text if version else ""
        )
    day = changes.get("day", post.day)
    if day != post.day:
        await record_move(session, post, day if isinstance(day, date) else None)
        values |= {"day": day, "day_reason": ""}
    if values:
        await posts_repo.update_post(
            session, organization_id, post_id, **values, edited_at=datetime.now(UTC)
        )
        events.tell_organization(session, organization_id, "post", post_id)
    return await get(session, organization_id, user_id, post_id)


async def mark_copied(
    session: AsyncSession, organization_id: UUID, user_id: UUID, post_id: UUID
) -> None:
    post = await lock_own(session, organization_id, user_id, post_id)
    await add_event(session, post, user_id, "copied")
    events.tell_organization(session, organization_id, "post", post_id)


async def mark_posted(
    session: AsyncSession, organization_id: UUID, user_id: UUID, post_id: UUID
) -> OpenPost:
    post = await lock_own(session, organization_id, user_id, post_id)
    if post.state != "posted":
        version = await get_version(session, organization_id, post)
        if version is None or not version.text.strip():
            raise AppError("VALIDATION_FAILED", "Write the post first", 422)
        if count_characters(version.text) > MOST_CHARACTERS:
            raise AppError("POST_TOO_LONG", "LinkedIn takes 3,000 characters at most", 422)
        await posts_repo.update_post(
            session,
            organization_id,
            post_id,
            state="posted",
            question=None,
            posted_at=datetime.now(UTC),
            posted_text=version.text,
        )
        await add_event(session, post, user_id, "posted")
        events.tell_organization(session, organization_id, "post", post_id)
    return await get(session, organization_id, user_id, post_id)


async def mark_not_posted(
    session: AsyncSession, organization_id: UUID, user_id: UUID, post_id: UUID
) -> OpenPost:
    post = await lock_own(session, organization_id, user_id, post_id)
    if post.state == "posted":
        version = await get_version(session, organization_id, post)
        await posts_repo.update_post(
            session,
            organization_id,
            post_id,
            state="ready" if version and version.text.strip() else "planned",
            posted_at=None,
            posted_text=None,
        )
        await add_event(session, post, user_id, "not_posted")
        events.tell_organization(session, organization_id, "post", post_id)
    return await get(session, organization_id, user_id, post_id)


async def delete(
    session: AsyncSession, organization_id: UUID, user_id: UUID, post_id: UUID
) -> None:
    post = await lock_own(session, organization_id, user_id, post_id)
    await posts_repo.update_post(session, organization_id, post_id, deleted_at=datetime.now(UTC))
    await add_event(session, post, user_id, "deleted")
    events.tell_organization(session, organization_id, "post", post_id)


async def recover(
    session: AsyncSession, organization_id: UUID, user_id: UUID, post_id: UUID
) -> OpenPost:
    post = await lock_own(session, organization_id, user_id, post_id, deleted=True)
    if post.deleted_at is not None:
        await posts_repo.update_post(session, organization_id, post_id, deleted_at=None)
        await add_event(session, post, user_id, "recovered")
        events.tell_organization(session, organization_id, "post", post_id)
    return await get(session, organization_id, user_id, post_id)


async def delete_drafts(session: AsyncSession, organization_id: UUID, user_id: UUID) -> None:
    for post_id in await posts_repo.delete_drafts(session, organization_id, user_id):
        events.tell_organization(session, organization_id, "post", post_id)
