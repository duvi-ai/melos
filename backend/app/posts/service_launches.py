from collections.abc import Sequence
from datetime import UTC, date, datetime
from uuid import UUID

from app.database import AsyncSession
from app.errors import AppError
from app.events import service as events
from app.posts import repository as posts_repo
from app.posts import repository_planning as planning_repo
from app.posts import service as posts
from app.posts import service_drafts as drafts
from app.posts.models import Post
from app.posts.repository import PostFilters, PostRow


def is_untouched(post: Post) -> bool:
    return post.edited_at is None and post.state != "posted"


async def list_parts(
    session: AsyncSession, organization_id: UUID, launch_ids: Sequence[UUID]
) -> dict[UUID, list[PostRow]]:
    parts: dict[UUID, list[PostRow]] = {launch_id: [] for launch_id in launch_ids}
    if parts:
        filters = PostFilters(launch_ids=launch_ids)
        for row in await posts_repo.list_days(session, organization_id, filters):
            if row[0].launch_id is not None:
                parts[row[0].launch_id].append(row)
    return parts


async def lock_part(
    session: AsyncSession, organization_id: UUID, launch_id: UUID, post_id: UUID
) -> Post:
    post = await posts_repo.lock_post(session, organization_id, post_id)
    if post is None or post.deleted_at is not None or post.launch_id != launch_id:
        raise AppError("POST_NOT_FOUND", "Post not found", 404)
    return post


async def lock_open_parts(
    session: AsyncSession, organization_id: UUID, launch_id: UUID
) -> list[Post]:
    return await planning_repo.lock_open_parts(session, organization_id, launch_id)


async def change_topic(session: AsyncSession, post: Post, topic: str) -> None:
    version = await posts.get_version(session, post.organization_id, post)
    await posts_repo.save_words(
        session,
        post.organization_id,
        post.id,
        topic=topic,
        text=version.text if version else "",
    )
    await posts_repo.update_post(session, post.organization_id, post.id, topic=topic, angle="")
    events.tell_organization(session, post.organization_id, "post", post.id)


async def move(session: AsyncSession, post: Post, day: date, *, by: UUID) -> None:
    await posts.record_move(session, post, day, by=by)
    await posts_repo.update_post(session, post.organization_id, post.id, day=day)
    events.tell_organization(session, post.organization_id, "post", post.id)


async def write_untouched_again(session: AsyncSession, post: Post) -> bool:
    if is_untouched(post):
        await drafts.write_again(session, post)
        return True
    return False


async def leave_out(session: AsyncSession, post: Post, *, by: UUID) -> bool:
    is_deleted = is_untouched(post)
    if is_deleted:
        await posts.add_event(session, post, by, "deleted")
    await posts_repo.update_post(
        session,
        post.organization_id,
        post.id,
        launch_id=None,
        deleted_at=datetime.now(UTC) if is_deleted else None,
    )
    events.tell_organization(session, post.organization_id, "post", post.id)
    return is_deleted
