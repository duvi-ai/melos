from collections.abc import Sequence
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import ColumnElement, Select, delete, func, or_, select, tuple_, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.comments.models import Comment, CommentReaction, ReactionKind, RequestState
from app.users.models import User

type CommentRow = tuple[Comment, User]
type ReactionRow = tuple[UUID, ReactionKind, User]


def _select_rows(*conditions: ColumnElement[bool]) -> Select[Comment, User]:
    return select(Comment, User).join(User, User.id == Comment.user_id).where(*conditions)


async def add_comment(
    session: AsyncSession, organization_id: UUID, post_id: UUID, user_id: UUID, **values: Any
) -> UUID:
    comment = Comment(organization_id=organization_id, post_id=post_id, user_id=user_id, **values)
    session.add(comment)
    await session.flush()
    return comment.id


async def get_comment(
    session: AsyncSession, organization_id: UUID, comment_id: UUID
) -> CommentRow | None:
    result = await session.execute(
        _select_rows(
            Comment.organization_id == organization_id, Comment.id == comment_id
        ).execution_options(populate_existing=True)
    )
    row = result.one_or_none()
    return (row[0], row[1]) if row else None


async def keep_comment(session: AsyncSession, organization_id: UUID, comment_id: UUID) -> bool:
    return (
        await session.scalar(
            select(Comment.id)
            .where(Comment.organization_id == organization_id, Comment.id == comment_id)
            .with_for_update(read=True, key_share=True)
        )
    ) is not None


async def get_thread(
    session: AsyncSession, organization_id: UUID, post_id: UUID, thread_id: UUID
) -> Comment | None:
    return await session.scalar(
        select(Comment).where(
            Comment.organization_id == organization_id,
            Comment.post_id == post_id,
            Comment.parent_id.is_(None),
            Comment.id == thread_id,
        )
    )


async def list_threads(
    session: AsyncSession,
    organization_id: UUID,
    post_id: UUID,
    *,
    cursor: Comment | None,
    limit: int,
) -> list[CommentRow]:
    conditions = [
        Comment.organization_id == organization_id,
        Comment.post_id == post_id,
        Comment.parent_id.is_(None),
    ]
    if cursor is not None:
        conditions.append(
            tuple_(Comment.created_at, Comment.id) < tuple_(cursor.created_at, cursor.id)
        )
    result = await session.execute(
        _select_rows(*conditions)
        .order_by(Comment.created_at.desc(), Comment.id.desc())
        .limit(limit + 1)
    )
    return [(row[0], row[1]) for row in result.all()]


async def list_replies(
    session: AsyncSession, organization_id: UUID, thread_ids: Sequence[UUID]
) -> list[CommentRow]:
    result = await session.execute(
        _select_rows(
            Comment.organization_id == organization_id, Comment.parent_id.in_(thread_ids)
        ).order_by(Comment.created_at, Comment.id)
    )
    return [(row[0], row[1]) for row in result.all()]


async def count_replies(session: AsyncSession, organization_id: UUID, thread_id: UUID) -> int:
    return (
        await session.scalar(
            select(func.count())
            .select_from(Comment)
            .where(Comment.organization_id == organization_id, Comment.parent_id == thread_id)
        )
    ) or 0


async def list_reactions(
    session: AsyncSession, organization_id: UUID, comment_ids: Sequence[UUID]
) -> list[ReactionRow]:
    result = await session.execute(
        select(CommentReaction.comment_id, CommentReaction.kind, User)
        .join(User, User.id == CommentReaction.user_id)
        .where(
            CommentReaction.organization_id == organization_id,
            CommentReaction.comment_id.in_(comment_ids),
        )
        .order_by(CommentReaction.created_at, CommentReaction.id)
    )
    return [(row[0], row[1], row[2]) for row in result.all()]


async def add_reaction(
    session: AsyncSession,
    organization_id: UUID,
    comment_id: UUID,
    user_id: UUID,
    kind: ReactionKind,
) -> bool:
    added = await session.scalar(
        insert(CommentReaction)
        .values(
            organization_id=organization_id,
            comment_id=comment_id,
            user_id=user_id,
            kind=kind,
        )
        .on_conflict_do_nothing(constraint="uq_comment_reactions_comment_user_kind")
        .returning(CommentReaction.id)
    )
    return added is not None


async def delete_reaction(
    session: AsyncSession,
    organization_id: UUID,
    comment_id: UUID,
    user_id: UUID,
    kind: ReactionKind,
) -> bool:
    removed = await session.scalar(
        delete(CommentReaction)
        .where(
            CommentReaction.organization_id == organization_id,
            CommentReaction.comment_id == comment_id,
            CommentReaction.user_id == user_id,
            CommentReaction.kind == kind,
        )
        .returning(CommentReaction.id)
    )
    return removed is not None


async def set_text(
    session: AsyncSession,
    organization_id: UUID,
    comment_id: UUID,
    *,
    text: str,
    edited_at: datetime,
) -> None:
    await session.execute(
        update(Comment)
        .where(Comment.organization_id == organization_id, Comment.id == comment_id)
        .values(text=text, edited_at=edited_at)
        .execution_options(synchronize_session=False)
    )


async def get_request(
    session: AsyncSession, organization_id: UUID, user_id: UUID, comment_id: UUID
) -> Comment | None:
    return await session.scalar(
        select(Comment)
        .where(
            Comment.organization_id == organization_id,
            Comment.user_id == user_id,
            Comment.id == comment_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )


async def set_request_state(
    session: AsyncSession, organization_id: UUID, comment_id: UUID, state: RequestState
) -> None:
    await session.execute(
        update(Comment)
        .where(Comment.organization_id == organization_id, Comment.id == comment_id)
        .values(request_state=state)
        .execution_options(synchronize_session=False)
    )


async def close_question(
    session: AsyncSession, organization_id: UUID, thread_id: UUID, user_id: UUID
) -> bool:
    closed = await session.scalars(
        update(Comment)
        .where(
            Comment.organization_id == organization_id,
            or_(Comment.id == thread_id, Comment.parent_id == thread_id),
            Comment.user_id == user_id,
            Comment.request_state == "question",
        )
        .values(request_state="answered")
        .returning(Comment.id)
        .execution_options(synchronize_session=False)
    )
    return bool(closed.all())


async def set_done(
    session: AsyncSession,
    organization_id: UUID,
    comment_id: UUID,
    *,
    done_at: datetime | None,
    done_by: UUID | None,
) -> None:
    await session.execute(
        update(Comment)
        .where(Comment.organization_id == organization_id, Comment.id == comment_id)
        .values(done_at=done_at, done_by=done_by)
        .execution_options(synchronize_session=False)
    )


async def delete_comment(session: AsyncSession, organization_id: UUID, comment_id: UUID) -> None:
    await session.execute(
        delete(Comment).where(Comment.organization_id == organization_id, Comment.id == comment_id)
    )
