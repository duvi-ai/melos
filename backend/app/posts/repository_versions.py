from datetime import datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import func, select, tuple_, union_all, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.posts.models import EventKind, Maker, PostEvent, PostVersion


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
) -> PostVersion:
    version = PostVersion(
        id=uuid4(),
        organization_id=organization_id,
        post_id=post_id,
        number=number,
        text=text,
        media_ids=media_ids,
        made_by=made_by,
        based_on=based_on,
    )
    session.add(version)
    await session.flush()
    return version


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


async def list_history(
    session: AsyncSession,
    organization_id: UUID,
    post_id: UUID,
    *,
    offset_id: UUID | None,
    limit: int,
) -> tuple[list[PostVersion | PostEvent], bool, UUID | None, bool]:
    entries = union_all(
        *(
            select(table.created_at, table.id).where(
                table.organization_id == organization_id, table.post_id == post_id
            )
            for table in (PostVersion, PostEvent)
        )
    ).subquery()
    statement = select(entries.c.id)
    if offset_id is not None:
        cursor: tuple[datetime, UUID] | None = (
            await session.execute(
                select(entries.c.created_at, entries.c.id).where(entries.c.id == offset_id)
            )
        ).one_or_none()
        if cursor is None:
            return [], False, None, True
        statement = statement.where(tuple_(entries.c.created_at, entries.c.id) < tuple_(*cursor))
    found = await session.execute(
        statement.order_by(entries.c.created_at.desc(), entries.c.id.desc()).limit(limit + 1)
    )
    ids = list(found.scalars().all())
    page = ids[:limit]
    by_id: dict[UUID, PostVersion | PostEvent] = {}
    for table in (PostVersion, PostEvent):
        rows = await session.scalars(
            select(table).where(table.organization_id == organization_id, table.id.in_(page))
        )
        by_id |= {row.id: row for row in rows}
    has_more = len(ids) > limit
    return [by_id[id] for id in page], has_more, page[-1] if has_more else None, False
