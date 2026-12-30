from datetime import UTC, datetime
from uuid import UUID

from app.comments import repository as comments_repo
from app.comments.repository import CommentRow
from app.database import AsyncSession
from app.errors import AppError
from app.events import service as events
from app.posts import service as posts
from app.posts import service_versions as versions


async def _get(
    session: AsyncSession, organization_id: UUID, user_id: UUID, comment_id: UUID
) -> CommentRow:
    row = await comments_repo.get_comment(session, organization_id, comment_id)
    if row is None:
        raise AppError("COMMENT_NOT_FOUND", "Comment not found", 404)
    await posts.get(session, organization_id, user_id, row[0].post_id)
    return row


async def add(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    post_id: UUID,
    *,
    text: str,
    version_number: int | None,
    quote: str | None,
    quote_start: int | None,
) -> CommentRow:
    await posts.check_exists(session, organization_id, post_id)
    if version_number is not None:
        await versions.check_exists(session, organization_id, post_id, version_number)
    comment_id = await comments_repo.add_comment(
        session,
        organization_id,
        post_id,
        user_id,
        text=text,
        version_number=version_number,
        quote=quote,
        quote_start=quote_start,
    )
    events.tell_organization(session, organization_id, "comment", post_id)
    return await _get(session, organization_id, user_id, comment_id)


async def list_page(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    post_id: UUID,
    *,
    offset_id: UUID | None = None,
    limit: int,
) -> tuple[list[CommentRow], bool, UUID | None]:
    await posts.get(session, organization_id, user_id, post_id)
    rows, has_more, next_offset_id, cursor_missing = await comments_repo.list_comments(
        session, organization_id, post_id, offset_id=offset_id, limit=limit
    )
    if cursor_missing:
        raise AppError("CURSOR_NOT_FOUND", "Page cursor was not found", 404)
    return rows, has_more, next_offset_id


async def _settle(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    comment_id: UUID,
    *,
    done: bool,
) -> CommentRow:
    comment, _ = await _get(session, organization_id, user_id, comment_id)
    post = await posts.lock_own(session, organization_id, user_id, comment.post_id)
    comment, _ = await _get(session, organization_id, user_id, comment_id)
    if (comment.done_at is not None) != done:
        await comments_repo.set_done(
            session,
            organization_id,
            comment_id,
            done_at=datetime.now(UTC) if done else None,
            done_by=user_id if done else None,
        )
        if done:
            await posts.add_event(session, post, user_id, "comment_done")
        events.tell_organization(session, organization_id, "comment", post.id)
    return await _get(session, organization_id, user_id, comment_id)


async def mark_done(
    session: AsyncSession, organization_id: UUID, user_id: UUID, comment_id: UUID
) -> CommentRow:
    return await _settle(session, organization_id, user_id, comment_id, done=True)


async def reopen(
    session: AsyncSession, organization_id: UUID, user_id: UUID, comment_id: UUID
) -> CommentRow:
    return await _settle(session, organization_id, user_id, comment_id, done=False)


async def delete(
    session: AsyncSession, organization_id: UUID, user_id: UUID, comment_id: UUID
) -> None:
    comment, _ = await _get(session, organization_id, user_id, comment_id)
    if comment.user_id != user_id:
        raise AppError("FORBIDDEN", "Only the person who wrote a comment can delete it", 403)
    await comments_repo.delete_comment(session, organization_id, comment_id)
    events.tell_organization(session, organization_id, "comment", comment.post_id)
