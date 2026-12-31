import re
from collections.abc import Mapping
from uuid import UUID

from app.comments import repository as comments_repo
from app.comments.models import Comment, RequestState
from app.database import AsyncSession
from app.events import service as events
from app.jobs import service as jobs
from app.posts import service as posts

ASK_KIND = "agent.comment"
OPEN = {"seen", "working"}
MENTION = re.compile(r"(?<![\w@])@melos(?!\w|[.-]\w)", re.IGNORECASE)


async def ask(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    post_id: UUID,
    *,
    thread_id: UUID,
    comment_id: UUID,
    text: str,
) -> None:
    goes_on = await comments_repo.close_question(session, organization_id, thread_id, user_id)
    if not goes_on:
        if not MENTION.search(text):
            return
        opened = await posts.get(session, organization_id, user_id, post_id)
        if opened.person.id != user_id:
            return
    await comments_repo.set_request_state(session, organization_id, comment_id, "seen")
    await jobs.add(
        session,
        ASK_KIND,
        organization_id=organization_id,
        user_id=user_id,
        payload={"comment_id": str(comment_id)},
        lock_key=f"person:{organization_id}:{user_id}",
        once_key=f"comment:{comment_id}",
    )


async def get(
    session: AsyncSession, organization_id: UUID, user_id: UUID, comment_id: UUID
) -> Comment | None:
    comment = await comments_repo.get_request(session, organization_id, user_id, comment_id)
    return comment if comment and comment.request_state in OPEN else None


async def start(
    session: AsyncSession, organization_id: UUID, user_id: UUID, comment_id: UUID
) -> Comment | None:
    comment = await get(session, organization_id, user_id, comment_id)
    if comment is None:
        return None
    await comments_repo.set_request_state(session, organization_id, comment_id, "working")
    events.tell_organization(session, organization_id, "comment", comment.post_id)
    return comment


async def answer(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    comment_id: UUID,
    *,
    state: RequestState,
    text: str,
    version_number: int | None = None,
    others: Mapping[UUID, str] | None = None,
) -> None:
    comment = await get(session, organization_id, user_id, comment_id)
    if comment is None:
        return
    await comments_repo.set_request_state(session, organization_id, comment_id, state)
    asked_in = comment.parent_id or comment.id
    for thread_id, said in [*(others or {}).items(), (asked_in, text)]:
        if await comments_repo.keep_comment(session, organization_id, thread_id):
            await comments_repo.add_comment(
                session,
                organization_id,
                comment.post_id,
                user_id,
                parent_id=thread_id,
                text=said,
                made_by="melos",
                version_number=version_number if thread_id == asked_in else None,
            )
    events.tell_organization(session, organization_id, "comment", comment.post_id)
