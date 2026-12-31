from typing import Annotated, Self
from uuid import UUID

from pydantic import Field, model_validator

from app.agent.tools import AgentTool, Work
from app.chat.service import changes
from app.database import transaction
from app.posts.schemas import Topic
from app.posts.service import posts
from app.schemas import Body

NAME = "update_post"


class UpdatePost(Body):
    post_id: Annotated[UUID, Field(description="A post of this person")]
    topic: Annotated[
        Topic | None, Field(description="What it is about, in three to eight words")
    ] = None
    posted: Annotated[
        bool | None,
        Field(
            description="True when they say they put it on LinkedIn, False when they say they "
            "didn't"
        ),
    ] = None
    deleted: Annotated[
        bool | None, Field(description="True to delete it, False to bring a deleted one back")
    ] = None

    @model_validator(mode="after")
    def check_one(self) -> Self:
        if len(self.model_dump(exclude_none=True)) != 2:
            raise ValueError("Give the post_id and exactly one thing to change")
        return self


def _write_title(given: UpdatePost) -> str:
    if given.deleted is not None:
        return "Deleted a post" if given.deleted else "Brought a post back"
    if given.posted is not None:
        return "Marked as posted" if given.posted else "Marked as not posted"
    return "Changed the topic"


async def _update_post(work: Work, given: UpdatePost) -> str:
    owner = work.organization_id, work.user_id
    title = _write_title(given)
    async with transaction() as session:
        opened = await posts.get(session, *owner, given.post_id)
        await changes.make(
            session,
            *owner,
            key=work.get_key(NAME, given),
            page="post",
            target_id=given.post_id,
            wanted=given.model_dump(exclude={"post_id"}, exclude_none=True),
            title=title,
            text=given.topic or opened.post.topic or "No topic yet",
        )
    return f"{title}. They see a card for it, with Undo."


UPDATE_POST = AgentTool(
    name=NAME,
    description="""\
Delete a post of this person, bring a deleted one back, mark one as posted or not posted, or \
change its topic.

Use it when they ask for exactly that, or say they posted one.
Not for its words, use edit or write. Not for its day, use plan. Not for a colleague's part in a \
launch, use update_launch_part.""",
    input=UpdatePost,
    describe=lambda _: "Updating the post",
    run=_update_post,
)
