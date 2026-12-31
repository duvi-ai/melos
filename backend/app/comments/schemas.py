from datetime import datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import Field, StringConstraints, model_validator

from app.schemas import Body, Out
from app.users.schemas import PersonOut

ReactionKind = Literal["thumbs_up", "heart", "laugh", "party", "eyes"]
CommentText = Annotated[str, Field(min_length=1, max_length=400)]
Quote = Annotated[str, StringConstraints(strip_whitespace=False, min_length=1, max_length=160)]


class CommentIn(Body):
    text: CommentText
    version_number: Annotated[int, Field(ge=1)] | None = None
    quote: Quote | None = None
    quote_start: Annotated[int, Field(ge=0, lt=2**31)] | None = None

    @model_validator(mode="after")
    def check_quote(self) -> Self:
        given = {value is not None for value in (self.quote, self.quote_start)}
        if len(given) > 1 or (self.quote is not None and self.version_number is None):
            raise ValueError("Quoted words need their position and version")
        return self


class CommentTextIn(Body):
    text: CommentText


class ReactionOut(Out):
    kind: ReactionKind
    people: list[PersonOut]


class ChangeOut(Out):
    action_id: UUID
    undone_at: datetime | None


class CommentOut(Out):
    id: UUID
    author: PersonOut
    made_by: Literal["person", "melos"]
    text: str
    request_state: Literal["seen", "working", "changed", "answered", "question", "failed"] | None
    change: ChangeOut | None
    reactions: list[ReactionOut]
    edited_at: datetime | None
    created_at: datetime


class ThreadOut(CommentOut):
    quote: str | None
    quote_start: int | None
    version_number: int | None
    done_at: datetime | None
    replies: list[CommentOut]


class ThreadListOut(Out):
    comments: list[ThreadOut]
    has_more: bool
    next_offset_id: UUID | None
