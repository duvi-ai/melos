from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import Field

from app.features.schemas import FeatureNameOut
from app.schemas import Line, Out, Text
from app.users.schemas import PersonOut

Headline = Annotated[Line, Field(min_length=1, max_length=160)]
Detail = Annotated[Text, Field(max_length=600)]


class UsedInOut(Out):
    id: UUID
    topic: str


class UpdateOut(Out):
    id: UUID
    person: PersonOut
    feature: FeatureNameOut
    headline: str
    detail: str
    created_at: datetime
    posts: list[UsedInOut]


class UpdateListOut(Out):
    updates: list[UpdateOut]
    has_more: bool
    next_offset_id: UUID | None


class CloseOut(Out):
    update: UpdateOut
    score: Annotated[int, Field(ge=0, le=100)]
    linked: list[UUID]
    further: list[UpdateOut]


class CloseListOut(Out):
    update: UpdateOut
    close: list[CloseOut]
