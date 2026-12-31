from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import Field, model_validator

from app.agent.tools import AgentTool, Work
from app.chat.service import changes
from app.comments import service as comments
from app.comments.schemas import CommentText
from app.database import AsyncSession, transaction
from app.posts.service import posts
from app.schemas import Body

NAME = "comment"
TITLES = {
    "add": "Commented",
    "reply": "Replied to a comment",
    "change": "Changed a comment",
    "delete": "Deleted a comment",
    "done": "Marked a comment as done",
    "reopen": "Opened a comment again",
}
WITH_TEXT = {"add", "reply", "change"}


class WriteComment(Body):
    do: Annotated[
        Literal["add", "reply", "change", "delete", "done", "reopen"],
        Field(
            description="change and delete are for their own comments. done and reopen are for "
            "the first comment under their own post"
        ),
    ]
    post_id: Annotated[UUID, Field(description="The post it is under")]
    comment_id: Annotated[UUID | None, Field(description="For everything but add")] = None
    text: Annotated[
        CommentText | None,
        Field(description="For add, reply and change. It stands there under their name"),
    ] = None

    @model_validator(mode="after")
    def check_request(self) -> Self:
        if (self.do in WITH_TEXT) != bool(self.text):
            raise ValueError("Give a text to add, reply or change, and only then")
        if (self.do == "add") == bool(self.comment_id):
            raise ValueError("Give the comment_id for everything but add")
        return self


async def _change(session: AsyncSession, work: Work, given: WriteComment) -> None:
    owner = work.organization_id, work.user_id
    text = given.text or ""
    if given.comment_id is None:
        await comments.add(
            session,
            *owner,
            given.post_id,
            text=text,
            version_number=None,
            quote=None,
            quote_start=None,
        )
        return
    match given.do:
        case "reply":
            await comments.reply(session, *owner, given.comment_id, text=text)
        case "change":
            await comments.change_text(session, *owner, given.comment_id, text=text)
        case "delete":
            await comments.delete(session, *owner, given.comment_id)
        case "done":
            await comments.mark_done(session, *owner, given.comment_id)
        case _:
            await comments.reopen(session, *owner, given.comment_id)


async def _comment(work: Work, given: WriteComment) -> str:
    owner = work.organization_id, work.user_id
    title = TITLES[given.do]
    async with transaction() as session:
        post = (await posts.get(session, *owner, given.post_id)).post
        await _change(session, work, given)
        await changes.tell(
            session,
            *owner,
            key=work.get_key(NAME, given),
            page="post",
            target_id=given.post_id,
            title=title,
            text=given.text or post.topic,
        )
    return f"{title}. They see a card for it."


COMMENT = AgentTool(
    name=NAME,
    description="""\
Comment on a post, or reply to, change, delete, close or open a comment. The words stand there \
under this person's name, and colleagues read them. Read the post with look_up first: it gives \
the ids.

Use it when they ask you to answer someone, or say a comment is dealt with. Write only what they \
want said.""",
    input=WriteComment,
    describe=lambda _: "Working on the comments",
    run=_comment,
)
