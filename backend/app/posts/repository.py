from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import (
    ColumnElement,
    Result,
    Select,
    delete,
    exists,
    func,
    insert,
    literal_column,
    or_,
    select,
    tuple_,
    update,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.comments.models import Comment
from app.features.models import Feature
from app.organizations.models import Membership
from app.posts.models import Post, PostState, PostUpdate, PostVersion
from app.updates.models import Update
from app.users.models import User

SEARCH_WORDS = ("simple", "english")

type PostRow = tuple[Post, User, Feature | None]


@dataclass(frozen=True)
class PostFilters:
    user_ids: list[UUID] | None = None
    team_id: UUID | None = None
    launch_ids: Sequence[UUID] | None = None
    state: PostState | None = None
    first_day: date | None = None
    last_day: date | None = None
    deleted_of: UUID | None = None
    not_of: UUID | None = None
    newer_than: timedelta | None = None


def _select_rows(*conditions: ColumnElement[bool]) -> Select[Post, User, Feature]:
    return (
        select(Post, User, Feature)
        .join(User, User.id == Post.user_id)
        .outerjoin(Feature, Feature.id == Post.feature_id)
        .where(*conditions)
        .execution_options(populate_existing=True)
    )


def _to_rows(result: Result[Post, User, Feature]) -> list[PostRow]:
    rows: list[PostRow] = [(row[0], row[1], row[2]) for row in result.all()]
    return rows


def _filter(organization_id: UUID, filters: PostFilters) -> list[ColumnElement[bool]]:
    conditions = [Post.organization_id == organization_id]
    if filters.deleted_of is not None:
        conditions += [Post.deleted_at.is_not(None), Post.user_id == filters.deleted_of]
    else:
        conditions.append(Post.deleted_at.is_(None))
    if filters.user_ids:
        conditions.append(Post.user_id.in_(filters.user_ids))
    if filters.team_id is not None:
        conditions.append(
            Post.user_id.in_(
                select(Membership.user_id).where(
                    Membership.organization_id == organization_id,
                    Membership.team_id == filters.team_id,
                )
            )
        )
    if filters.launch_ids is not None:
        conditions.append(Post.launch_id.in_(filters.launch_ids))
    if filters.state is not None:
        conditions.append(Post.state == filters.state)
    if filters.first_day is not None:
        conditions.append(Post.day >= filters.first_day)
    if filters.last_day is not None:
        conditions.append(Post.day <= filters.last_day)
    if filters.not_of is not None:
        conditions.append(Post.user_id != filters.not_of)
    if filters.newer_than is not None:
        conditions.append(
            func.coalesce(Post.posted_at, Post.created_at) > func.now() - filters.newer_than
        )
    return conditions


async def add_post(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    topic: str,
    angle: str,
    day: date | None,
    day_reason: str,
    feature_id: UUID | None,
    launch_id: UUID | None,
) -> Post:
    post = Post(
        organization_id=organization_id,
        user_id=user_id,
        topic=topic,
        angle=angle,
        day=day,
        day_reason=day_reason,
        feature_id=feature_id,
        launch_id=launch_id,
    )
    session.add(post)
    await session.flush()
    return post


async def add_updates(
    session: AsyncSession, organization_id: UUID, post_id: UUID, update_ids: Sequence[UUID]
) -> None:
    await session.execute(
        insert(PostUpdate),
        [
            {"organization_id": organization_id, "post_id": post_id, "update_id": update_id}
            for update_id in update_ids
        ],
    )


async def list_feature_ids(
    session: AsyncSession, organization_id: UUID, update_ids: Sequence[UUID]
) -> list[UUID]:
    result = await session.execute(
        select(Update.feature_id)
        .where(Update.organization_id == organization_id, Update.id.in_(update_ids))
        .order_by(Update.created_at.desc())
    )
    return list(result.scalars().all())


async def list_updates(session: AsyncSession, organization_id: UUID, post_id: UUID) -> list[Update]:
    result = await session.execute(
        select(Update)
        .join(PostUpdate, PostUpdate.update_id == Update.id)
        .where(PostUpdate.organization_id == organization_id, PostUpdate.post_id == post_id)
        .order_by(Update.created_at.desc(), Update.id.desc())
    )
    return list(result.scalars().all())


async def list_using(
    session: AsyncSession, organization_id: UUID, update_ids: Sequence[UUID]
) -> list[tuple[UUID, Post]]:
    result = await session.execute(
        select(PostUpdate.update_id, Post)
        .join(Post, Post.id == PostUpdate.post_id)
        .where(
            PostUpdate.organization_id == organization_id,
            PostUpdate.update_id.in_(update_ids),
            Post.deleted_at.is_(None),
        )
        .order_by(Post.created_at.desc(), Post.id.desc())
    )
    return [(row[0], row[1]) for row in result.all()]


async def lock_post(session: AsyncSession, organization_id: UUID, post_id: UUID) -> Post | None:
    return await session.scalar(
        select(Post)
        .where(Post.organization_id == organization_id, Post.id == post_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )


async def get_post(session: AsyncSession, organization_id: UUID, post_id: UUID) -> PostRow | None:
    result = await session.execute(
        _select_rows(Post.organization_id == organization_id, Post.id == post_id)
    )
    row = result.one_or_none()
    return (row[0], row[1], row[2]) if row else None


async def update_post(
    session: AsyncSession, organization_id: UUID, post_id: UUID, **values: Any
) -> None:
    await session.execute(
        update(Post)
        .where(Post.organization_id == organization_id, Post.id == post_id)
        .values(**values)
        .execution_options(synchronize_session=False)
    )


async def delete_drafts(session: AsyncSession, organization_id: UUID, user_id: UUID) -> list[UUID]:
    result = await session.execute(
        delete(Post)
        .where(
            Post.organization_id == organization_id,
            Post.user_id == user_id,
            Post.state != "posted",
        )
        .returning(Post.id)
    )
    return list(result.scalars().all())


async def list_days(
    session: AsyncSession, organization_id: UUID, filters: PostFilters
) -> list[PostRow]:
    result = await session.execute(
        _select_rows(*_filter(organization_id, filters)).order_by(
            Post.day, Post.created_at, Post.id
        )
    )
    return _to_rows(result)


async def list_posts(
    session: AsyncSession,
    organization_id: UUID,
    filters: PostFilters,
    *,
    cursor: Post | None,
    limit: int,
) -> list[PostRow]:
    conditions = _filter(organization_id, filters)
    if cursor is not None:
        conditions.append(tuple_(Post.created_at, Post.id) < tuple_(cursor.created_at, cursor.id))
    result = await session.execute(
        _select_rows(*conditions).order_by(Post.created_at.desc(), Post.id.desc()).limit(limit + 1)
    )
    return _to_rows(result)


async def list_by_ids(
    session: AsyncSession, organization_id: UUID, post_ids: list[UUID]
) -> list[PostRow]:
    result = await session.execute(
        _select_rows(Post.organization_id == organization_id, Post.id.in_(post_ids))
    )
    return _to_rows(result)


async def count_threads(
    session: AsyncSession, organization_id: UUID, post_ids: Sequence[UUID]
) -> dict[UUID, int]:
    result = await session.execute(
        select(Comment.post_id, func.count())
        .where(
            Comment.organization_id == organization_id,
            Comment.post_id.in_(post_ids),
            Comment.parent_id.is_(None),
            Comment.done_at.is_(None),
        )
        .group_by(Comment.post_id)
    )
    return {row[0]: row[1] for row in result.all()}


async def save_words(
    session: AsyncSession, organization_id: UUID, post_id: UUID, *, topic: str, text: str
) -> None:
    parts = [
        func.setweight(func.to_tsvector(words, part), literal_column(weight))
        for part, weight in ((topic, "'A'"), (text, "'B'"))
        for words in SEARCH_WORDS
    ]
    search = parts[0]
    for part in parts[1:]:
        search = search.op("||")(part)
    await session.execute(
        update(Post)
        .where(Post.organization_id == organization_id, Post.id == post_id)
        .values(search=search)
        .execution_options(synchronize_session=False)
    )


async def rank_by_words(
    session: AsyncSession,
    organization_id: UUID,
    filters: PostFilters,
    *,
    query: str,
    limit: int,
) -> list[UUID]:
    asks = [func.websearch_to_tsquery(words, query) for words in SEARCH_WORDS]
    rank = func.greatest(*(func.ts_rank_cd(Post.search, ask) for ask in asks))
    result = await session.execute(
        select(Post.id)
        .where(
            *_filter(organization_id, filters),
            or_(*(Post.search.op("@@")(ask) for ask in asks)),
        )
        .order_by(rank.desc(), Post.created_at.desc(), Post.id.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


async def rank_by_meaning(
    session: AsyncSession,
    organization_id: UUID,
    filters: PostFilters,
    *,
    vector: list[float],
    least: float,
    limit: int,
) -> list[UUID]:
    distance = Post.embedding.cosine_distance(vector)
    result = await session.execute(
        select(Post.id)
        .where(
            *_filter(organization_id, filters),
            Post.embedding.is_not(None),
            distance <= 1 - least,
        )
        .order_by(distance, Post.id)
        .limit(limit)
    )
    return list(result.scalars().all())


def _is_unembedded() -> ColumnElement[bool]:
    return Post.embedding.is_(None) & PostVersion.text.regexp_match(r"\S")


def _select_unembedded(*conditions: ColumnElement[bool]) -> Select[Post, PostVersion]:
    return (
        select(Post, PostVersion)
        .join(PostVersion, PostVersion.id == Post.version_id)
        .where(_is_unembedded(), *conditions)
    )


async def get_unembedded(
    session: AsyncSession, organization_id: UUID, post_id: UUID
) -> tuple[Post, PostVersion] | None:
    result = await session.execute(
        _select_unembedded(Post.organization_id == organization_id, Post.id == post_id)
    )
    row = result.one_or_none()
    return (row[0], row[1]) if row else None


async def list_unembedded_everywhere(
    session: AsyncSession, *, after: UUID | None, limit: int
) -> list[tuple[Post, PostVersion]]:
    statement = _select_unembedded().order_by(Post.id).limit(limit)
    if after is not None:
        statement = statement.where(Post.id > after)
    return [(row[0], row[1]) for row in (await session.execute(statement)).all()]


async def has_unembedded(
    session: AsyncSession, organization_id: UUID, *, older_than: timedelta
) -> bool:
    waiting = _select_unembedded(
        Post.organization_id == organization_id,
        PostVersion.updated_at < func.now() - older_than,
    )
    return bool(await session.scalar(select(exists(waiting.with_only_columns(Post.id)))))


async def save_embedding(
    session: AsyncSession, organization_id: UUID, post_id: UUID, vector: list[float]
) -> None:
    await session.execute(
        update(Post)
        .where(Post.organization_id == organization_id, Post.id == post_id)
        .values(embedding=vector)
        .execution_options(synchronize_session=False)
    )


async def forget_embeddings_everywhere(session: AsyncSession) -> None:
    await session.execute(update(Post).where(Post.embedding.is_not(None)).values(embedding=None))
