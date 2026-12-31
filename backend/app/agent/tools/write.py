from typing import Annotated, Self
from uuid import UUID

from pydantic import Field, model_validator

from app.agent.tools import AgentTool, Work
from app.chat import service as chat
from app.database import AsyncSession, transaction
from app.posts import service as posts
from app.posts import service_drafts as drafts
from app.posts.schemas import MOST_UPDATES, Topic
from app.posts.service import OpenPost
from app.schemas import Body
from app.users import service as users

NAME = "write"


class Write(Body):
    post_id: Annotated[
        UUID | None, Field(description="The post to write. Leave it out to start a new one")
    ] = None
    topic: Annotated[
        Topic, Field(description="Only for a new post: what it is about, in three to eight words")
    ] = ""
    update_ids: list[UUID] = Field(
        default_factory=list,
        max_length=MOST_UPDATES,
        description="Only for a new post: the updates it tells of",
    )
    request: Annotated[
        str,
        Field(
            max_length=600,
            description="What they want from it, in their words, with any fact they told you "
            "that no update has. Leave it out if they said nothing about it",
        ),
    ] = ""

    @model_validator(mode="after")
    def check_request(self) -> Self:
        if self.post_id is None and not self.topic:
            raise ValueError("Give the post_id, or the topic of a new post")
        if self.post_id is not None and (self.topic or self.update_ids):
            raise ValueError("With a post_id, leave out topic and update_ids")
        return self


async def _start_new(session: AsyncSession, work: Work, given: Write) -> OpenPost:
    return await posts.create(
        session,
        work.organization_id,
        work.user_id,
        topic=given.topic,
        day=await users.read_today(session, work.user_id),
        update_ids=given.update_ids,
    )


async def start_draft(
    session: AsyncSession, work: Work, opened: OpenPost, *, key: str, request: str = ""
) -> None:
    owner = work.organization_id, work.user_id
    await drafts.start(session, *owner, opened.post.id)
    await chat.add_action(
        session,
        *owner,
        key=key,
        kind="post_written",
        target_id=opened.post.id,
        before={
            "topic": opened.post.topic,
            "request": request or None,
            "version_id": str(opened.version.id) if opened.version else None,
        },
    )


async def _write(work: Work, given: Write) -> str:
    owner = work.organization_id, work.user_id
    async with transaction() as session:
        opened = (
            await _start_new(session, work, given)
            if given.post_id is None
            else await posts.get(session, *owner, given.post_id)
        )
        await start_draft(
            session, work, opened, key=work.get_key(NAME, given), request=given.request
        )
    return (
        f"Started on post {opened.post.id}. It takes a minute or two and goes on by itself. They "
        "see a card for it under your answer. Say in one sentence what it is based on."
    )


WRITE = AgentTool(
    name=NAME,
    description="""\
Write a whole post for this person, or write one again from the start. It runs by itself, and \
they find the draft in Write.

Use it when they ask for a post, a draft, or a rewrite of all of it. For a new one, look up the \
updates first and give their ids. If a post about the same thing is there already, use its id.
Not for changing a part of a post, use edit. Not when they only ask for an idea, an opening or \
your opinion.""",
    input=Write,
    describe=lambda _: "Starting on the post",
    run=_write,
)
