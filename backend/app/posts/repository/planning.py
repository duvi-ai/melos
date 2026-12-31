from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from uuid import UUID

from sqlalchemy import exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.posts.models import Post, PostUpdate
from app.updates.models import Update


@dataclass(frozen=True)
class Pace:
    unused: int
    last_posted_at: datetime | None


async def list_untold(
    session: AsyncSession, organization_id: UUID, user_id: UUID, *, since: timedelta, limit: int
) -> list[UUID]:
    result = await session.scalars(
        select(Update.id)
        .where(
            Update.organization_id == organization_id,
            Update.user_id == user_id,
            Update.created_at > func.now() - since,
            ~exists().where(PostUpdate.update_id == Update.id),
        )
        .order_by(Update.created_at.desc(), Update.id.desc())
        .limit(limit)
    )
    return list(result)


async def list_told(
    session: AsyncSession, organization_id: UUID, update_ids: Sequence[UUID]
) -> list[UUID]:
    result = await session.scalars(
        select(PostUpdate.update_id)
        .where(PostUpdate.organization_id == organization_id, PostUpdate.update_id.in_(update_ids))
        .distinct()
    )
    return list(result)


async def read_pace(
    session: AsyncSession, organization_id: UUID, user_id: UUID, *, today: date
) -> Pace:
    result = await session.execute(
        select(
            func.count().filter(Post.state == "ready", or_(Post.day.is_(None), Post.day < today)),
            func.max(Post.posted_at),
        ).where(
            Post.organization_id == organization_id,
            Post.user_id == user_id,
            Post.deleted_at.is_(None),
        )
    )
    unused, last_posted_at = result.one()
    return Pace(unused, last_posted_at)


async def list_near(
    session: AsyncSession, organization_id: UUID, post: Post, *, first_day: date, last_day: date
) -> list[Post]:
    result = await session.scalars(
        select(Post)
        .where(
            Post.organization_id == organization_id,
            Post.feature_id == post.feature_id,
            Post.user_id != post.user_id,
            Post.day.between(first_day, last_day),
            Post.state != "posted",
            Post.deleted_at.is_(None),
        )
        .order_by(Post.created_at, Post.id)
    )
    return list(result)


async def lock_open_parts(
    session: AsyncSession, organization_id: UUID, launch_id: UUID
) -> list[Post]:
    result = await session.scalars(
        select(Post)
        .where(
            Post.organization_id == organization_id,
            Post.launch_id == launch_id,
            Post.state != "posted",
            Post.deleted_at.is_(None),
        )
        .order_by(Post.day, Post.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return list(result)
