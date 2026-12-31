from collections.abc import Collection
from dataclasses import dataclass, field
from typing import Annotated
from uuid import UUID

from pydantic import Field

from app.agent.tools import AgentTool, Work
from app.comments.schemas import CommentText
from app.errors import AppError
from app.schemas import Body

MOST_OTHERS = 20


@dataclass
class Answered:
    text: str = ""
    is_question: bool = False
    others: dict[UUID, str] = field(default_factory=dict)

    def is_done(self) -> bool:
        return bool(self.text)


class Other(Body):
    comment_id: Annotated[UUID, Field(description="The comment you dealt with")]
    text: Annotated[CommentText, Field(description="What you did about it, in one sentence")]


class Answer(Body):
    text: Annotated[
        CommentText,
        Field(description="What you say under the comment they asked in, in one sentence"),
    ]
    is_question: Annotated[
        bool, Field(description="True when you need their answer before you can go on")
    ] = False
    others: list[Other] = Field(
        default_factory=list,
        max_length=MOST_OTHERS,
        description="Only when you dealt with other comments too: one sentence for each",
    )


def offer_answer(answered: Answered, *, others: Collection[UUID]) -> AgentTool[Answer]:
    async def answer(_: Work, given: Answer) -> str:
        unknown = [other.comment_id for other in given.others if other.comment_id not in others]
        if unknown:
            raise AppError(
                "COMMENT_NOT_FOUND",
                f"{unknown[0]} is not another open comment of this post. Use the ids on the page, "
                "and leave out the comment they asked in.",
                404,
            )
        answered.text = given.text
        answered.is_question = given.is_question
        answered.others = {other.comment_id: other.text for other in given.others}
        return "Answered."

    return AgentTool(
        name="answer",
        description="End your work, once, last: what you say under the comments.",
        input=Answer,
        describe=lambda _: "Answering",
        run=answer,
    )
