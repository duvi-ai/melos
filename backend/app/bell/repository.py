from uuid import UUID

from sqlalchemy import func, select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.comments.models import Comment
from app.posts.models import Post
from app.users.models import User

type BellRow = tuple[Comment, User, Post]


async def get_comment(
    session: AsyncSession, organization_id: UUID, comment_id: UUID
) -> Comment | None:
    return await session.scalar(
        select(Comment).where(Comment.organization_id == organization_id, Comment.id == comment_id)
    )


async def list_waiting(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    cursor: Comment | None,
    limit: int,
) -> list[BellRow]:
    on_own_posts = (
        select(Comment.id)
        .join(Post, Post.id == Comment.post_id)
        .where(
            Post.organization_id == organization_id,
            Post.user_id == user_id,
            Comment.parent_id.is_(None),
            Comment.done_at.is_(None),
        )
    )
    taken_part_in = select(func.coalesce(Comment.parent_id, Comment.id)).where(
        Comment.organization_id == organization_id, Comment.user_id == user_id
    )
    thread = aliased(Comment)
    reply = aliased(Comment)
    last_reply = (
        select(reply.id)
        .where(reply.organization_id == organization_id, reply.parent_id == thread.id)
        .order_by(reply.created_at.desc(), reply.id.desc())
        .limit(1)
        .lateral()
    )
    statement = (
        select(Comment, User, Post)
        .select_from(thread)
        .join(Post, Post.id == thread.post_id)
        .outerjoin(last_reply, last_reply.c.id.is_not(None))
        .join(Comment, Comment.id == func.coalesce(last_reply.c.id, thread.id))
        .join(User, User.id == Comment.user_id)
        .where(
            thread.organization_id == organization_id,
            thread.id.in_(on_own_posts.union(taken_part_in)),
            thread.done_at.is_(None),
            Post.deleted_at.is_(None),
            Comment.user_id != user_id,
        )
        .order_by(Comment.created_at.desc(), Comment.id.desc())
        .limit(limit + 1)
    )
    if cursor is not None:
        statement = statement.where(
            tuple_(Comment.created_at, Comment.id) < tuple_(cursor.created_at, cursor.id)
        )
    return [(row[0], row[1], row[2]) for row in (await session.execute(statement)).all()]
