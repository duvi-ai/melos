from datetime import date
from uuid import UUID

from app.comments import service as comments
from app.database import AsyncSession
from app.posts import service as posts

MOST_THREADS = 20


def describe_day(day: date) -> str:
    return f"{day:%A} {day.isoformat()}"


async def describe_open_post(
    session: AsyncSession, organization_id: UUID, user_id: UUID, post_id: UUID
) -> str:
    opened = await posts.get(session, organization_id, user_id, post_id)
    post = opened.post
    text = opened.version.text if opened.version else ""
    lines = [
        f"id {post.id}",
        f"Author: {opened.person.name}",
        f"State: {'deleted' if post.deleted_at else post.state}",
        f"Topic: {post.topic or 'none yet'}",
        f"Day: {describe_day(post.day) if post.day else 'none yet'}",
        *(f"Written from: {update.headline} {update.detail}".rstrip() for update in opened.updates),
        f"Text, {posts.count_characters(text)} characters:" if text else "Text: nothing yet",
        text,
    ]
    threads, _, _ = await comments.list_page(
        session, organization_id, user_id, post_id, limit=MOST_THREADS
    )
    for thread in threads:
        if thread.first.comment.done_at is None:
            quote = thread.first.comment.quote
            about = f' on "{quote}"' if quote else ""
            lines.append(
                f"Open comment by {thread.first.author.name}{about}: {thread.first.comment.text}"
            )
            lines += [f"  {said.author.name}: {said.comment.text}" for said in thread.replies]
    return "\n".join(line for line in lines if line)
