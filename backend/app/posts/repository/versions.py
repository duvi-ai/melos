from collections.abc import Sequence
from datetime import timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import func, select, tuple_, union_all, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.posts.models import EventKind, Maker, Post, PostEvent, PostVersion
from app.users.models import User


async def get_version(
    session: AsyncSession, organization_id: UUID, post_id: UUID, version_id: UUID
) -> PostVersion | None:
    return await session.scalar(
        select(PostVersion)
        .where(
            PostVersion.organization_id == organization_id,
            PostVersion.post_id == post_id,
            PostVersion.id == version_id,
        )
        .execution_options(populate_existing=True)
    )


async def get_last_number(session: AsyncSession, organization_id: UUID, post_id: UUID) -> int:
    last = await session.scalar(
        select(func.max(PostVersion.number)).where(
            PostVersion.organization_id == organization_id, PostVersion.post_id == post_id
        )
    )
    return last or 0


async def add_version(
    session: AsyncSession,
    organization_id: UUID,
    post_id: UUID,
    *,
    number: int,
    text: str,
    media_ids: list[UUID],
    made_by: Maker,
    based_on: int | None,
    request: str | None = None,
) -> PostVersion:
    version = PostVersion(
        organization_id=organization_id,
        post_id=post_id,
        number=number,
        text=text,
        media_ids=media_ids,
        made_by=made_by,
        based_on=based_on,
        request=request,
    )
    session.add(version)
    await session.flush()
    return version


async def list_texts(
    session: AsyncSession, organization_id: UUID, post_id: UUID, numbers: Sequence[int]
) -> dict[int, str]:
    result = await session.execute(
        select(PostVersion.number, PostVersion.text).where(
            PostVersion.organization_id == organization_id,
            PostVersion.post_id == post_id,
            PostVersion.number.in_(numbers),
        )
    )
    return {number: text for number, text in result}


async def list_posted(
    session: AsyncSession, organization_id: UUID, user_id: UUID, *, limit: int
) -> list[tuple[str, str | None]]:
    drafted = (
        select(PostVersion.text)
        .where(
            PostVersion.organization_id == organization_id,
            PostVersion.post_id == Post.id,
            PostVersion.made_by == "melos",
        )
        .order_by(PostVersion.number.desc())
        .limit(1)
        .scalar_subquery()
    )
    result = await session.execute(
        select(func.coalesce(Post.posted_text, ""), drafted)
        .where(
            Post.organization_id == organization_id,
            Post.user_id == user_id,
            Post.state == "posted",
            Post.deleted_at.is_(None),
        )
        .order_by(Post.posted_at.desc())
        .limit(limit)
    )
    return [(row[0], row[1]) for row in result]


async def change_text(
    session: AsyncSession, organization_id: UUID, version_id: UUID, text: str
) -> None:
    await session.execute(
        update(PostVersion)
        .where(PostVersion.organization_id == organization_id, PostVersion.id == version_id)
        .values(text=text)
        .execution_options(synchronize_session=False)
    )


async def is_newer_than(
    session: AsyncSession, organization_id: UUID, version_id: UUID, age: timedelta
) -> bool:
    found = await session.scalar(
        select(PostVersion.id).where(
            PostVersion.organization_id == organization_id,
            PostVersion.id == version_id,
            PostVersion.updated_at > func.now() - age,
        )
    )
    return found is not None


async def add_event(
    session: AsyncSession,
    organization_id: UUID,
    post_id: UUID,
    user_id: UUID,
    kind: EventKind,
    detail: dict[str, Any],
) -> None:
    session.add(
        PostEvent(
            organization_id=organization_id,
            post_id=post_id,
            user_id=user_id,
            kind=kind,
            detail=detail,
        )
    )
    await session.flush()


async def has_event_on(
    session: AsyncSession, organization_id: UUID, post_id: UUID, number: int
) -> bool:
    found = await session.scalar(
        select(PostEvent.id)
        .where(
            PostEvent.organization_id == organization_id,
            PostEvent.post_id == post_id,
            PostEvent.detail["version"].as_integer() == number,
        )
        .limit(1)
    )
    return found is not None


async def get_entry(
    session: AsyncSession, organization_id: UUID, post_id: UUID, entry_id: UUID
) -> PostVersion | PostEvent | None:
    for table in (PostVersion, PostEvent):
        entry = await session.scalar(
            select(table).where(
                table.organization_id == organization_id,
                table.post_id == post_id,
                table.id == entry_id,
            )
        )
        if entry is not None:
            return entry
    return None


async def list_people(
    session: AsyncSession, organization_id: UUID, post_id: UUID
) -> dict[UUID, User]:
    result = await session.scalars(
        select(User).where(
            User.id.in_(
                select(PostEvent.user_id).where(
                    PostEvent.organization_id == organization_id, PostEvent.post_id == post_id
                )
            )
        )
    )
    return {person.id: person for person in result}


async def list_history(
    session: AsyncSession,
    organization_id: UUID,
    post_id: UUID,
    *,
    cursor: PostVersion | PostEvent | None,
    limit: int,
) -> list[PostVersion | PostEvent]:
    entries = union_all(
        *(
            select(table.created_at, table.id).where(
                table.organization_id == organization_id, table.post_id == post_id
            )
            for table in (PostVersion, PostEvent)
        )
    ).subquery()
    statement = select(entries.c.id)
    if cursor is not None:
        statement = statement.where(
            tuple_(entries.c.created_at, entries.c.id) < tuple_(cursor.created_at, cursor.id)
        )
    found = await session.scalars(
        statement.order_by(entries.c.created_at.desc(), entries.c.id.desc()).limit(limit + 1)
    )
    ids = found.all()
    by_id: dict[UUID, PostVersion | PostEvent] = {}
    for table in (PostVersion, PostEvent):
        rows = await session.scalars(
            select(table).where(table.organization_id == organization_id, table.id.in_(ids))
        )
        by_id |= {row.id: row for row in rows}
    return [by_id[id] for id in ids]
