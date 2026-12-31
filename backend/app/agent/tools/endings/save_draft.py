from dataclasses import dataclass, field
from typing import Annotated, Self
from uuid import UUID

from pydantic import Field, model_validator

from app.agent.tools import AgentTool, Work
from app.posts.schemas import MAX_SAVED_LENGTH, MOST_UPDATES, Topic
from app.schemas import Body


@dataclass
class Handed:
    text: str = ""
    question: str = ""
    topic: str = ""
    update_ids: list[UUID] = field(default_factory=list)

    def is_done(self) -> bool:
        return bool(self.text or self.question)

    def clear(self) -> None:
        self.text = ""
        self.question = ""
        self.topic = ""
        self.update_ids = []


class SaveDraft(Body):
    text: Annotated[
        str,
        Field(
            max_length=MAX_SAVED_LENGTH,
            description="The whole post, only the words that go on LinkedIn, no Markdown",
        ),
    ] = ""
    update_ids: list[UUID] = Field(
        default_factory=list,
        max_length=MOST_UPDATES,
        description="The updates the post is told from",
    )
    topic: Annotated[
        Topic,
        Field(
            description="Only when the post has no topic yet: what it is about, in three to "
            "eight words"
        ),
    ] = ""
    question: Annotated[
        str,
        Field(
            max_length=200,
            description="The one question for the author. Beside a text: what would make it "
            "better. Without a text: what makes a post possible at all",
        ),
    ] = ""

    @model_validator(mode="after")
    def check_any(self) -> Self:
        if not self.text and not self.question:
            raise ValueError("Give the text, or a question when there is no post without it")
        return self


def offer_save_draft(handed: Handed) -> AgentTool[SaveDraft]:
    async def save(_: Work, given: SaveDraft) -> str:
        handed.text = given.text
        handed.question = given.question
        handed.topic = given.topic
        handed.update_ids = given.update_ids
        return "Handed in."

    return AgentTool(
        name="save_draft",
        description=(
            "Hand in your work: the finished post, with the one question that would make it "
            "better, or only the question when there is no post without its answer. This ends "
            "your work, so do it once, last."
        ),
        input=SaveDraft,
        describe=lambda _: "Handing in",
        run=save,
    )
