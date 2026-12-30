from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import (
    ColumnElement,
    Float,
    Select,
    any_,
    case,
    delete,
    exists,
    func,
    or_,
    select,
    text,
    tuple_,
    update,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.models import Feature
from app.organizations.models import Membership, Organization
from app.updates.models import Update
from app.users.models import User

type UpdateRow = tuple[Update, Feature, User]


@dataclass(frozen=True)
class UpdateFilters:
    feature_ids: list[UUID] | None = None
    feature_key: str | None = None
    user_ids: list[UUID] | None = None
    person: str | None = None
    start: datetime | None = None
    end: datetime | None = None


def _select_rows(*filters: ColumnElement[bool]) -> Select[Update, Feature, User]:
    return (
        select(Update, Feature, User)
        .join(Feature, Feature.id == Update.feature_id)
        .join(User, User.id == Update.user_id)
        .where(*filters)
    )


def _filter(organization_id: UUID, filters: UpdateFilters) -> list[ColumnElement[bool]]:
    conditions = [Update.organization_id == organization_id]
    if filters.feature_ids:
        conditions.append(Update.feature_id.in_(filters.feature_ids))
    if filters.feature_key:
        conditions.append(Feature.name_key == filters.feature_key)
    if filters.user_ids:
        conditions.append(Update.user_id.in_(filters.user_ids))
    if filters.person:
        conditions.append(User.name.icontains(filters.person, autoescape=True))
    if filters.start is not None:
        conditions.append(Update.created_at >= filters.start)
    if filters.end is not None:
        conditions.append(Update.created_at < filters.end)
    return conditions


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


async def delete_update(
    session: AsyncSession, organization_id: UUID, update_id: UUID
) -> list[float] | None:
    result = await session.execute(
        delete(Update)
        .where(Update.organization_id == organization_id, Update.id == update_id)
        .returning(Update.embedding)
    )
    return result.scalar_one_or_none()


async def list_updates(
    session: AsyncSession,
    organization_id: UUID,
    filters: UpdateFilters,
    *,
    offset_id: UUID | None = None,
    limit: int,
) -> tuple[list[UpdateRow], bool, UUID | None, bool]:
    conditions = _filter(organization_id, filters)
    if offset_id is not None:
        cursor = (
            await session.execute(
                _select_rows(*conditions, Update.id == offset_id).with_only_columns(
                    Update.created_at, Update.id
                )
            )
        ).one_or_none()
        if cursor is None:
            return [], False, None, True
        conditions.append(tuple_(Update.created_at, Update.id) < tuple_(*cursor))

    result = await session.execute(
        _select_rows(*conditions)
        .order_by(Update.created_at.desc(), Update.id.desc())
        .limit(limit + 1)
    )
    rows = [(row[0], row[1], row[2]) for row in result.all()]
    has_more = len(rows) > limit
    page = rows[:limit]
    return page, has_more, page[-1][0].id if has_more else None, False


async def list_by_ids(
    session: AsyncSession, organization_id: UUID, update_ids: list[UUID]
) -> list[UpdateRow]:
    result = await session.execute(
        _select_rows(Update.organization_id == organization_id, Update.id.in_(update_ids))
    )
    return [(row[0], row[1], row[2]) for row in result.all()]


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


async def rank_by_words(
    session: AsyncSession,
    organization_id: UUID,
    filters: UpdateFilters,
    *,
    query: str,
    limit: int,
) -> list[UUID]:
    rank = func.greatest(
        *(
            func.ts_rank_cd(Update.search, func.websearch_to_tsquery(words, query))
            for words in ("simple", "english")
        )
    )
    result = await session.execute(
        _select_rows(*_filter(organization_id, filters), _matches(organization_id, query))
        .with_only_columns(Update.id)
        .order_by(rank.desc(), Update.created_at.desc(), Update.id.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


async def rank_by_meaning(
    session: AsyncSession,
    organization_id: UUID,
    filters: UpdateFilters,
    *,
    vector: list[float],
    least: float,
    limit: int,
) -> list[UUID]:
    distance = Update.embedding.cosine_distance(vector)
    result = await session.execute(
        _select_rows(
            *_filter(organization_id, filters),
            Update.embedding.is_not(None),
            distance <= 1 - least,
        )
        .with_only_columns(Update.id)
        .order_by(distance, Update.id)
        .limit(limit)
    )
    return list(result.scalars().all())


def _without_average(enough: int) -> ColumnElement[list[float]]:
    return case(
        (
            Feature.embedding_count >= enough,
            Update.embedding.op("-")(Feature.embedding_average),
        ),
        (
            Organization.embedding_count >= enough,
            Update.embedding.op("-")(Organization.embedding_average),
        ),
        else_=Update.embedding,
    )


async def list_near(
    session: AsyncSession,
    organization_id: UUID,
    update_id: UUID,
    *,
    enough: int,
    limit: int,
) -> list[tuple[UpdateRow, float, list[str]]]:
    own = _without_average(enough)
    opened = (
        select(own)
        .select_from(Update)
        .join(Feature, Feature.id == Update.feature_id)
        .join(Organization, Organization.id == Update.organization_id)
        .where(Update.organization_id == organization_id, Update.id == update_id)
        .correlate(None)
        .scalar_subquery()
    )
    distance = own.op("<=>", return_type=Float)(opened)
    stems = func.tsvector_to_array(func.to_tsvector("english", Update.headline))
    result = await session.execute(
        _select_rows(
            Update.organization_id == organization_id,
            Update.embedding.is_not(None),
        )
        .join(Organization, Organization.id == Update.organization_id)
        .add_columns(1 - distance, stems)
        .order_by(distance, Update.id)
        .limit(limit)
    )
    return [((row[0], row[1], row[2]), float(row[3]), list(row[4])) for row in result.all()]


async def get_unembedded(
    session: AsyncSession, organization_id: UUID, update_id: UUID
) -> tuple[Update, Feature] | None:
    result = await session.execute(
        select(Update, Feature)
        .join(Feature, Feature.id == Update.feature_id)
        .where(
            Update.organization_id == organization_id,
            Update.id == update_id,
            Update.embedding.is_(None),
        )
    )
    row = result.one_or_none()
    return (row[0], row[1]) if row else None


async def list_unembedded_everywhere(
    session: AsyncSession, *, after: UUID | None, limit: int
) -> list[tuple[Update, Feature]]:
    statement = (
        select(Update, Feature)
        .join(Feature, Feature.id == Update.feature_id)
        .where(Update.embedding.is_(None))
        .order_by(Update.id)
        .limit(limit)
    )
    if after is not None:
        statement = statement.where(Update.id > after)
    return [(row[0], row[1]) for row in (await session.execute(statement)).all()]


async def has_unembedded(
    session: AsyncSession, organization_id: UUID, *, older_than: timedelta
) -> bool:
    found = exists().where(
        Update.organization_id == organization_id,
        Update.embedding.is_(None),
        Update.created_at < func.now() - older_than,
    )
    return bool(await session.scalar(select(found)))


async def save_embedding(
    session: AsyncSession, organization_id: UUID, update_id: UUID, vector: list[float]
) -> UUID | None:
    result = await session.execute(
        update(Update)
        .where(
            Update.organization_id == organization_id,
            Update.id == update_id,
            Update.embedding.is_(None),
        )
        .values(embedding=vector)
        .returning(Update.feature_id)
    )
    return result.scalar_one_or_none()


async def forget_embeddings_everywhere(session: AsyncSession) -> None:
    await session.execute(
        update(Update).where(Update.embedding.is_not(None)).values(embedding=None)
    )
