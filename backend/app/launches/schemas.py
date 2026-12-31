from datetime import date, datetime
from typing import Annotated, Self
from uuid import UUID

from pydantic import Field, model_validator

from app.posts.schemas import PostRowOut
from app.schemas import Body, Day, Line, Out, Text
from app.users.schemas import PersonOut

LaunchName = Annotated[Line, Field(min_length=1, max_length=80)]
Facts = Annotated[Text, Field(min_length=1, max_length=2000)]
PartTopic = Annotated[Line, Field(min_length=1, max_length=80)]


class LaunchIn(Body):
    name: LaunchName
    day: Day
    facts: Facts


class LaunchPatchIn(Body):
    name: LaunchName | None = None
    day: Day | None = None
    facts: Facts | None = None


class LaunchPersonIn(Body):
    user_id: UUID


class LaunchPartIn(Body):
    topic: PartTopic | None = None
    day: Day | None = None

    @model_validator(mode="after")
    def check_one(self) -> Self:
        if self.topic is None and self.day is None:
            raise ValueError("Give the part or the day")
        return self


class LaunchOut(Out):
    id: UUID
    name: str
    day: date
    facts: str
    is_planning: bool
    has_failed: bool
    retry_at: datetime | None
    considered: list[PersonOut]
    posts: list[PostRowOut]


class LaunchListOut(Out):
    launches: list[LaunchOut]
    has_more: bool
    next_offset_id: UUID | None
