from collections.abc import Sequence
from datetime import date
from uuid import UUID
from zoneinfo import ZoneInfo

from app.comments import service as comments
from app.comments.service import Said, Thread
from app.database import AsyncSession
from app.launches import service as launches
from app.launches.service import OpenLaunch
from app.posts.models import Post
from app.posts.service import posts
from app.updates.service import UpdateRow

MOST_THREADS = 20


def describe_day(day: date) -> str:
    return f"{day:%A} {day.isoformat()}"


def describe_update(row: UpdateRow, zone: ZoneInfo) -> str:
    update, feature, sender = row
    return (
        f"{describe_day(update.created_at.astimezone(zone).date())} | {sender.name}"
        f" | {feature.name}: {update.headline} {update.detail}".rstrip()
        + f" | id {update.id}"
    )


def describe_launch(opened: OpenLaunch, *, without: UUID | None = None) -> str:
    launch = opened.launch
    others = [
        f"- {author.name}: {post.topic} {post.angle}".rstrip()
        for post, author, _ in opened.posts
        if post.id != without and post.topic
    ]
    return "\n".join(
        [
            f"Launch: {launch.name}, on {describe_day(launch.day)}",
            f"What is true about it:\n{launch.facts}",
            *(["Parts others tell already:", *others] if others else []),
        ]
    )


async def write_launch(session: AsyncSession, organization_id: UUID, post: Post) -> str:
    if post.launch_id is None:
        return ""
    opened = await launches.get(session, organization_id, post.launch_id)
    return describe_launch(opened, without=post.id)


def _describe_question(post: Post) -> str:
    if not post.question or post.state == "posted":
        return ""
    if post.state == "question":
        return f"You asked them, and wait for the answer: {post.question}"
    return f"It is ready. You also asked them, to make it better: {post.question}"


async def describe_post(
    session: AsyncSession, organization_id: UUID, user_id: UUID, post_id: UUID
) -> str:
    opened = await posts.get(session, organization_id, user_id, post_id)
    post = opened.post
    text = opened.version.text if opened.version else ""
    lines = [
        f"id {post.id}",
        f"Author: {opened.person.name}",
        f"State: {'deleted' if post.deleted_at else post.state}",
        "You are writing this one right now." if opened.is_writing else "",
        _describe_question(post),
        f"Topic: {post.topic or 'none yet'}",
        f"Day: {describe_day(post.day) if post.day else 'none yet'}",
        await write_launch(session, organization_id, post),
        *(f"Written from: {update.headline} {update.detail}".rstrip() for update in opened.updates),
        f"Text, {posts.count_characters(text)} characters:" if text else "Text: nothing yet",
        text,
    ]
    return "\n".join(line for line in lines if line)


async def list_open_threads(
    session: AsyncSession, organization_id: UUID, user_id: UUID, post_id: UUID
) -> list[Thread]:
    threads, _, _ = await comments.list_page(
        session, organization_id, user_id, post_id, limit=MOST_THREADS
    )
    return [thread for thread in threads if thread.first.comment.done_at is None]


def _name(said: Said) -> str:
    return "You, Melos" if said.comment.made_by == "melos" else said.author.name


def describe_threads(threads: Sequence[Thread], *, with_ids: bool = False) -> list[str]:
    lines: list[str] = []
    for thread in threads:
        first = thread.first
        about = f' on "{first.comment.quote}"' if first.comment.quote else ""
        id = f" {first.comment.id}" if with_ids else ""
        lines.append(f"Open comment{id} by {_name(first)}{about}: {first.comment.text}")
        lines += [
            f"  {f'Reply {said.comment.id} by ' if with_ids else ''}{_name(said)}: "
            f"{said.comment.text}"
            for said in thread.replies
        ]
    return lines


async def describe_open_post(
    session: AsyncSession, organization_id: UUID, user_id: UUID, post_id: UUID
) -> str:
    owner = organization_id, user_id
    post = await describe_post(session, *owner, post_id)
    threads = await list_open_threads(session, *owner, post_id)
    return "\n".join([post, *describe_threads(threads, with_ids=True)])
