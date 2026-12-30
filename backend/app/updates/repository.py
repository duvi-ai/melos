from datetime import date
from uuid import UUID, uuid4

from sqlalchemy import delete, func, or_, select, text, tuple_
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.models import Feature
from app.updates.models import Update
from app.users.models import User


async def lock_sender(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
) -> None:
    await session.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:lock_key, 0))"),
        {"lock_key": f"update:{organization_id}:{user_id}"},
    )


async def find_recent_duplicate(
    session: AsyncSession,
    organization_id: UUID,
    *,
    user_id: UUID,
    headline: str,
    detail: str,
    hours: int,
) -> Update | None:
    result = await session.execute(
        select(Update)
        .where(
            Update.organization_id == organization_id,
            Update.user_id == user_id,
            Update.headline == headline,
            Update.detail == detail,
            Update.created_at >= func.now() - func.make_interval(0, 0, 0, 0, hours),
        )
        .order_by(Update.created_at.desc(), Update.id.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def insert_update(
    session: AsyncSession,
    organization_id: UUID,
    *,
    user_id: UUID,
    connection_id: UUID | None,
    feature_id: UUID,
    headline: str,
    detail: str,
) -> Update:
    row = Update(
        id=uuid4(),
        organization_id=organization_id,
        user_id=user_id,
        connection_id=connection_id,
        feature_id=feature_id,
        headline=headline,
        detail=detail,
    )
    session.add(row)
    await session.flush()
    return row


async def get_with_details(
    session: AsyncSession,
    organization_id: UUID,
    update_id: UUID,
) -> tuple[Update, Feature, User] | None:
    result = await session.execute(
        select(Update, Feature, User)
        .join(Feature, Feature.id == Update.feature_id)
        .join(User, User.id == Update.user_id)
        .where(Update.organization_id == organization_id, Update.id == update_id)
    )
    row = result.one_or_none()
    if row is None:
        return None
    return row[0], row[1], row[2]


async def get_by_id(
    session: AsyncSession,
    organization_id: UUID,
    update_id: UUID,
) -> Update | None:
    result = await session.execute(
        select(Update).where(Update.organization_id == organization_id, Update.id == update_id)
    )
    return result.scalar_one_or_none()


async def delete_update(
    session: AsyncSession,
    organization_id: UUID,
    update_id: UUID,
) -> bool:
    result = await session.execute(
        delete(Update)
        .where(Update.organization_id == organization_id, Update.id == update_id)
        .returning(Update.id)
    )
    return result.scalar_one_or_none() is not None


async def list_updates(
    session: AsyncSession,
    organization_id: UUID,
    *,
    time_zone: str,
    query: str | None,
    feature_ids: list[UUID] | None,
    user_ids: list[UUID] | None,
    from_day: date | None,
    to_day: date | None,
    offset_id: UUID | None,
    limit: int,
) -> tuple[list[tuple[Update, Feature, User]], bool, UUID | None, bool]:
    filters = [Update.organization_id == organization_id]
    if feature_ids:
        filters.append(Update.feature_id.in_(feature_ids))
    if user_ids:
        filters.append(Update.user_id.in_(user_ids))
    if from_day is not None:
        filters.append(
            Update.created_at
            >= text("CAST(make_date(:fy, :fm, :fd) AS timestamp) AT TIME ZONE :tz").bindparams(
                fy=from_day.year,
                fm=from_day.month,
                fd=from_day.day,
                tz=time_zone,
            )
        )
    if to_day is not None:
        filters.append(
            Update.created_at
            < text(
                "(CAST(make_date(:ty, :tm, :td) AS timestamp) + interval '1 day') AT TIME ZONE :tz"
            ).bindparams(
                ty=to_day.year,
                tm=to_day.month,
                td=to_day.day,
                tz=time_zone,
            )
        )
    if query:
        feature_vector = func.to_tsvector("simple", Feature.name).op("||")(
            func.to_tsvector("english", Feature.name)
        )
        simple_query = func.websearch_to_tsquery("simple", query)
        english_query = func.websearch_to_tsquery("english", query)
        filters.append(
            or_(
                Update.search.op("@@")(simple_query),
                Update.search.op("@@")(english_query),
                feature_vector.op("@@")(simple_query),
                feature_vector.op("@@")(english_query),
            )
        )

    cursor_key = None
    if offset_id is not None:
        cursor_row = (
            await session.execute(
                select(Update.created_at, Update.id)
                .join(Feature, Feature.id == Update.feature_id)
                .where(*filters, Update.id == offset_id)
            )
        ).one_or_none()
        if cursor_row is None:
            return [], False, None, True
        cursor_key = (cursor_row[0], cursor_row[1])

    statement = (
        select(Update, Feature, User)
        .join(Feature, Feature.id == Update.feature_id)
        .join(User, User.id == Update.user_id)
        .where(*filters)
    )
    if cursor_key is not None:
        statement = statement.where(tuple_(Update.created_at, Update.id) < tuple_(*cursor_key))
    statement = statement.order_by(Update.created_at.desc(), Update.id.desc()).limit(limit + 1)
    rows = [(row[0], row[1], row[2]) for row in (await session.execute(statement)).all()]
    has_more = len(rows) > limit
    page = rows[:limit]
    next_offset_id = page[-1][0].id if has_more and page else None
    return page, has_more, next_offset_id, False
