from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from app.database import AsyncSession
from app.errors import AppError
from app.events import service as events
from app.jobs import service as jobs
from app.notes import service as notes
from app.notes.schemas import MAX_NOTE_LENGTH
from app.posts.models import Post, PostVersion
from app.posts.repository import posts as posts_repo
from app.posts.service import posts, versions
from app.posts.service.posts import DRAFT_KIND, OpenPost
from app.posts.service.versions import Seen

COULD_NOT_WRITE = "I couldn't write this one. What should it say above all?"


@dataclass(frozen=True)
class Saved:
    version: PostVersion
    is_current: bool


async def write_again(session: AsyncSession, post: Post, *, answered: str | None = None) -> None:
    await jobs.add(
        session,
        DRAFT_KIND,
        organization_id=post.organization_id,
        user_id=post.user_id,
        payload={"post_id": str(post.id), "answered": answered},
        lock_key=posts.get_lock_key(post.id),
    )
    events.tell_organization(session, post.organization_id, "post", post.id)


async def start(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    post_id: UUID,
    *,
    answered: str | None = None,
) -> OpenPost:
    post = await posts.lock_own(session, organization_id, user_id, post_id)
    if post.state == "posted":
        raise AppError("ALREADY_POSTED", "This post is already on LinkedIn", 409)
    if await posts.list_writing(session, organization_id, [post_id]):
        raise AppError("ALREADY_WRITING", "Melos is already writing this post", 409)
    await write_again(session, post, answered=answered)
    return await posts.get(session, organization_id, user_id, post_id)


async def answer(
    session: AsyncSession, organization_id: UUID, user_id: UUID, post_id: UUID, *, text: str
) -> OpenPost:
    post = await posts.lock_own(session, organization_id, user_id, post_id)
    if post.question is None:
        raise AppError("NOTHING_ASKED", "This question was already dealt with", 409)
    both = f"{post.question} {text}"
    needed_answer = post.state == "question"
    started = await start(
        session,
        organization_id,
        user_id,
        post_id,
        answered=f"You asked: {post.question}\nThey answered: {text}",
    )
    if needed_answer:
        await notes.add_note(
            session, organization_id, user_id, both if len(both) <= MAX_NOTE_LENGTH else text
        )
    return started


async def save(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    post_id: UUID,
    text: str,
    *,
    topic: str,
    update_ids: Sequence[UUID],
    based_on: Seen | None,
    question: str | None,
    needs_answer: bool,
) -> Saved:
    post = await posts.lock_own(session, organization_id, user_id, post_id)
    if topic and not post.topic:
        await posts_repo.update_post(session, organization_id, post_id, topic=topic)
    version, is_current = await versions.save_from_melos(
        session,
        organization_id,
        user_id,
        post_id,
        text,
        request="Wrote it again" if based_on else "Wrote the first draft",
        based_on=based_on,
        question=question,
        needs_answer=needs_answer,
    )
    if is_current:
        await posts.add_updates(session, organization_id, post_id, update_ids)
    return Saved(version, is_current)


async def ask(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    post_id: UUID,
    question: str,
    *,
    based_on: Seen | None,
) -> bool:
    post = await posts.lock_own(session, organization_id, user_id, post_id)
    current = await posts.get_version(session, organization_id, post)
    is_open = post.state != "posted" and versions.see(current) == based_on
    if is_open:
        await posts_repo.update_post(
            session,
            organization_id,
            post_id,
            state="question",
            question=question,
            asked_at=datetime.now(UTC),
        )
    events.tell_organization(session, organization_id, "post", post_id)
    return is_open


async def give_up(
    session: AsyncSession, organization_id: UUID, user_id: UUID, post_id: UUID
) -> None:
    try:
        post = await posts.lock_own(session, organization_id, user_id, post_id)
    except AppError:
        return
    version = await posts.get_version(session, organization_id, post)
    if post.state == "planned" and not (version and version.text.strip()):
        await posts_repo.update_post(
            session,
            organization_id,
            post_id,
            state="question",
            question=COULD_NOT_WRITE,
            asked_at=datetime.now(UTC),
        )
    events.tell_organization(session, organization_id, "post", post_id)
