from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import ColumnElement, Select, delete, select, tuple_, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.comments.models import Comment
from app.users.models import User

type CommentRow = tuple[Comment, User]


def _select_rows(*conditions: ColumnElement[bool]) -> Select[Comment, User]:
    return select(Comment, User).join(User, User.id == Comment.user_id).where(*conditions)


async def add_comment(
    session: AsyncSession, organization_id: UUID, post_id: UUID, user_id: UUID, **values: Any
) -> UUID:
    comment = Comment(
        id=uuid4(), organization_id=organization_id, post_id=post_id, user_id=user_id, **values
    )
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


async def list_comments(
    session: AsyncSession,
    organization_id: UUID,
    post_id: UUID,
    *,
    offset_id: UUID | None = None,
    limit: int,
) -> tuple[list[CommentRow], bool, UUID | None, bool]:
    conditions = [Comment.organization_id == organization_id, Comment.post_id == post_id]
    if offset_id is not None:
        cursor = (
            await session.execute(
                select(Comment.created_at, Comment.id).where(*conditions, Comment.id == offset_id)
            )
        ).one_or_none()
        if cursor is None:
            return [], False, None, True
        conditions.append(tuple_(Comment.created_at, Comment.id) < tuple_(*cursor))
    result = await session.execute(
        _select_rows(*conditions)
        .order_by(Comment.created_at.desc(), Comment.id.desc())
        .limit(limit + 1)
    )
    rows = [(row[0], row[1]) for row in result.all()]
    has_more = len(rows) > limit
    page = rows[:limit]
    return page, has_more, page[-1][0].id if has_more else None, False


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
