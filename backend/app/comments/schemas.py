from datetime import datetime
from typing import Annotated, Self
from uuid import UUID

from pydantic import Field, StringConstraints, model_validator

from app.schemas import Body, Out
from app.users.schemas import PersonOut

Quote = Annotated[str, StringConstraints(strip_whitespace=False, min_length=1, max_length=160)]


class CommentIn(Body):
    text: Annotated[str, Field(min_length=1, max_length=400)]
    version_number: Annotated[int, Field(ge=1)] | None = None
    quote: Quote | None = None
    quote_start: Annotated[int, Field(ge=0, lt=2**31)] | None = None

    @model_validator(mode="after")
    def check_quote(self) -> Self:
        given = {value is not None for value in (self.quote, self.quote_start)}
        if len(given) > 1 or (self.quote is not None and self.version_number is None):
            raise ValueError("Quoted words need their position and version")
        return self


class CommentOut(Out):
    id: UUID
    author: PersonOut
    text: str
    quote: str | None
    quote_start: int | None
    version_number: int | None
    done_at: datetime | None
    created_at: datetime


class CommentListOut(Out):
    comments: list[CommentOut]
    has_more: bool
    next_offset_id: UUID | None
