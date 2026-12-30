from datetime import datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import ColumnElement, Select, any_, delete, func, or_, select, text, tuple_
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.models import Feature
from app.organizations.models import Membership
from app.updates.models import Update
from app.users.models import User

type UpdateRow = tuple[Update, Feature, User]


def _select_rows(*filters: ColumnElement[bool]) -> Select[Update, Feature, User]:
    return (
        select(Update, Feature, User)
        .join(Feature, Feature.id == Update.feature_id)
        .join(User, User.id == Update.user_id)
        .where(*filters)
    )


def _matches(organization_id: UUID, query: str) -> ColumnElement[bool]:
    queries = [(words, func.websearch_to_tsquery(words, query)) for words in ("simple", "english")]
    named_features = (
        select(Feature.id)
        .where(
            Feature.organization_id == organization_id,
            or_(*(func.to_tsvector(words, Feature.name).op("@@")(ask) for words, ask in queries)),
        )
        .scalar_subquery()
    )
    named_people = (
        select(User.id)
        .join(Membership, Membership.user_id == User.id)
        .where(
            Membership.organization_id == organization_id,
            func.to_tsvector("simple", User.name).op("@@")(queries[0][1]),
        )
        .scalar_subquery()
    )
    return or_(
        *(Update.search.op("@@")(ask) for _, ask in queries),
        Update.feature_id == any_(func.array(named_features)),
        Update.user_id == any_(func.array(named_people)),
    )


async def lock_sender(session: AsyncSession, organization_id: UUID, user_id: UUID) -> None:
    await session.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:sender, 0))"),
        {"sender": f"update:{organization_id}:{user_id}"},
    )


async def get_same_since(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    headline: str,
    detail: str,
    since: timedelta,
) -> UpdateRow | None:
    result = await session.execute(
        _select_rows(
            Update.organization_id == organization_id,
            Update.user_id == user_id,
            Update.headline == headline,
            Update.detail == detail,
            Update.created_at > func.now() - since,
        )
        .order_by(Update.created_at.desc())
        .limit(1)
    )
    row = result.one_or_none()
    return (row[0], row[1], row[2]) if row else None


async def insert_update(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    connection_id: UUID,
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


async def get_update(
    session: AsyncSession,
    organization_id: UUID,
    update_id: UUID,
) -> UpdateRow | None:
    result = await session.execute(
        _select_rows(Update.organization_id == organization_id, Update.id == update_id)
    )
    row = result.one_or_none()
    return (row[0], row[1], row[2]) if row else None


async def delete_update(session: AsyncSession, organization_id: UUID, update_id: UUID) -> None:
    await session.execute(
        delete(Update).where(Update.organization_id == organization_id, Update.id == update_id)
    )


async def list_updates(
    session: AsyncSession,
    organization_id: UUID,
    *,
    query: str | None = None,
    feature_ids: list[UUID] | None = None,
    feature_key: str | None = None,
    user_ids: list[UUID] | None = None,
    person: str | None = None,
    start: datetime | None = None,
    end: datetime | None = None,
    offset_id: UUID | None = None,
    limit: int,
) -> tuple[list[UpdateRow], bool, UUID | None, bool]:
    filters = [Update.organization_id == organization_id]
    if query:
        filters.append(_matches(organization_id, query))
    if feature_ids:
        filters.append(Update.feature_id.in_(feature_ids))
    if feature_key:
        filters.append(Feature.name_key == feature_key)
    if user_ids:
        filters.append(Update.user_id.in_(user_ids))
    if person:
        filters.append(User.name.icontains(person, autoescape=True))
    if start is not None:
        filters.append(Update.created_at >= start)
    if end is not None:
        filters.append(Update.created_at < end)

    if offset_id is not None:
        cursor = (
            await session.execute(
                _select_rows(*filters, Update.id == offset_id).with_only_columns(
                    Update.created_at, Update.id
                )
            )
        ).one_or_none()
        if cursor is None:
            return [], False, None, True
        filters.append(tuple_(Update.created_at, Update.id) < tuple_(*cursor))

    result = await session.execute(
        _select_rows(*filters).order_by(Update.created_at.desc(), Update.id.desc()).limit(limit + 1)
    )
    rows = [(row[0], row[1], row[2]) for row in result.all()]
    has_more = len(rows) > limit
    page = rows[:limit]
    return page, has_more, page[-1][0].id if has_more else None, False
