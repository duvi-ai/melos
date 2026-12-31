from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import exists, func, or_, select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.comments.models import Comment
from app.posts.models import Post
from app.users.models import User


@dataclass(frozen=True)
class BellRow:
    id: UUID
    created_at: datetime
    text: str
    post: Post
    author: User | None = None
    thread_id: UUID | None = None
    is_reply: bool = False
    is_question: bool = False


type Cursor = tuple[datetime, UUID]


async def get_cursor(
    session: AsyncSession, organization_id: UUID, user_id: UUID, entry_id: UUID
) -> Cursor | None:
    comment = select(Comment.created_at).where(
        Comment.organization_id == organization_id, Comment.id == entry_id
    )
    question = select(Post.asked_at).where(
        Post.organization_id == organization_id, Post.user_id == user_id, Post.id == entry_id
    )
    created_at = await session.scalar(comment) or await session.scalar(question)
    return (created_at, entry_id) if created_at else None


async def list_questions(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    cursor: Cursor | None,
    limit: int,
) -> list[BellRow]:
    statement = (
        select(Post, Post.asked_at)
        .where(
            Post.organization_id == organization_id,
            Post.user_id == user_id,
            Post.state == "question",
            Post.asked_at.is_not(None),
            Post.deleted_at.is_(None),
        )
        .order_by(Post.asked_at.desc(), Post.id.desc())
        .limit(limit + 1)
    )
    if cursor is not None:
        statement = statement.where(tuple_(Post.asked_at, Post.id) < tuple_(*cursor))
    return [
        BellRow(
            id=post.id,
            created_at=moment,
            text=post.question or "",
            post=post,
            is_question=True,
        )
        for post, moment in (await session.execute(statement)).all()
        if moment is not None
    ]


async def list_comments(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    cursor: Cursor | None,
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
    asked = aliased(Comment)
    is_question = (
        exists()
        .where(
            asked.organization_id == organization_id,
            or_(asked.id == thread.id, asked.parent_id == thread.id),
            asked.request_state == "question",
        )
        .correlate(thread)
    )
    statement = (
        select(Comment, User, Post, is_question)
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
            or_(Comment.user_id != user_id, Comment.made_by == "melos"),
        )
        .order_by(Comment.created_at.desc(), Comment.id.desc())
        .limit(limit + 1)
    )
    if cursor is not None:
        statement = statement.where(tuple_(Comment.created_at, Comment.id) < tuple_(*cursor))
    return [
        BellRow(
            id=comment.id,
            created_at=comment.created_at,
            text=comment.text,
            post=post,
            author=None if comment.made_by == "melos" else author,
            thread_id=comment.parent_id or comment.id,
            is_reply=comment.parent_id is not None,
            is_question=comment.made_by == "melos" and has_question,
        )
        for comment, author, post, has_question in (await session.execute(statement)).all()
    ]
