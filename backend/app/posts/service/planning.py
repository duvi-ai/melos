from collections.abc import Sequence
from datetime import date, timedelta
from uuid import UUID

from app.database import AsyncSession
from app.errors import AppError
from app.events import service as events
from app.posts.models import Post
from app.posts.repository import planning as planning_repo
from app.posts.repository import posts as posts_repo
from app.posts.repository.planning import Pace
from app.posts.service import posts
from app.posts.service.posts import OpenPost
from app.users import service as users

NEAR = timedelta(days=2)
LOOK_BACK = timedelta(days=14)
MOST_UNTOLD = 50


def is_movable(post: Post) -> bool:
    return (
        post.edited_at is None
        and post.state != "posted"
        and post.launch_id is None
        and bool(post.day_reason)
    )


async def move(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    post_id: UUID,
    day: date,
    reason: str,
) -> OpenPost:
    post = await posts.lock_own(session, organization_id, user_id, post_id)
    if post.state == "posted":
        raise AppError("ALREADY_POSTED", "This post is already on LinkedIn", 409)
    if post.day == day:
        raise AppError("SAME_DAY", "The post is on that day already", 409)
    await posts.record_move(session, post, day)
    await posts_repo.update_post(session, organization_id, post_id, day=day, day_reason=reason)
    events.tell_organization(session, organization_id, "post", post_id)
    return await posts.get(session, organization_id, user_id, post_id)


async def undo_move(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    post_id: UUID,
    *,
    moved_to: date,
    day: date | None,
    reason: str,
) -> None:
    post = await posts.lock_own(session, organization_id, user_id, post_id)
    if post.state == "posted" or post.day != moved_to:
        raise AppError("CANNOT_UNDO", "The post changed since, so undoing would lose that", 409)
    if day is not None and day < await users.read_today(session, user_id):
        raise AppError("CANNOT_UNDO", "The day it was on is over", 409)
    await posts.record_move(session, post, day)
    await posts_repo.update_post(session, organization_id, post_id, day=day, day_reason=reason)
    events.tell_organization(session, organization_id, "post", post_id)


async def undo_plan(
    session: AsyncSession, organization_id: UUID, user_id: UUID, post_id: UUID
) -> None:
    post = await posts.lock_own(session, organization_id, user_id, post_id)
    if post.state == "posted" or post.edited_at is not None:
        raise AppError("CANNOT_UNDO", "You changed this post since. Delete it in Write", 409)
    await posts.delete(session, organization_id, user_id, post_id)


async def list_untold(session: AsyncSession, organization_id: UUID, user_id: UUID) -> list[UUID]:
    return await planning_repo.list_untold(
        session, organization_id, user_id, since=LOOK_BACK, limit=MOST_UNTOLD
    )


async def list_told(
    session: AsyncSession, organization_id: UUID, update_ids: Sequence[UUID]
) -> list[UUID]:
    return await planning_repo.list_told(session, organization_id, update_ids)


async def read_pace(session: AsyncSession, organization_id: UUID, user_id: UUID) -> Pace:
    today = await users.read_today(session, user_id)
    return await planning_repo.read_pace(session, organization_id, user_id, today=today)


def _is_near(post: Post, other: Post) -> bool:
    return (
        post.deleted_at is None
        and other.deleted_at is None
        and post.feature_id is not None
        and post.feature_id == other.feature_id
        and post.day is not None
        and other.day is not None
        and abs(post.day - other.day) <= NEAR
    )


async def list_to_move(
    session: AsyncSession, organization_id: UUID, post_id: UUID
) -> list[tuple[Post, Post]]:
    found = await posts.list_by_ids(session, organization_id, [post_id])
    if not found:
        return []
    post = found[0][0]
    if post.deleted_at is not None or post.day is None or post.feature_id is None:
        return []
    near = await planning_repo.list_near(
        session, organization_id, post, first_day=post.day - NEAR, last_day=post.day + NEAR
    )
    pairs: list[tuple[Post, Post]] = []
    for other in near:
        later, earlier = sorted((post, other), key=lambda one: one.created_at, reverse=True)
        if is_movable(later):
            pairs.append((later, earlier))
        elif is_movable(earlier):
            pairs.append((earlier, later))
    return pairs


async def is_still_near(
    session: AsyncSession, organization_id: UUID, post_id: UUID, other_id: UUID
) -> bool:
    rows = await posts.list_by_ids(session, organization_id, [post_id, other_id])
    if len(rows) < 2:
        return False
    post, other = rows[0][0], rows[1][0]
    return is_movable(post) and other.state != "posted" and _is_near(post, other)
