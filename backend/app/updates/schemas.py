from datetime import date, datetime
from typing import Annotated
from uuid import UUID

from pydantic import Field

from app.schemas import Line, Out, Text

Headline = Annotated[Line, Field(min_length=1, max_length=160)]
Detail = Annotated[Text, Field(max_length=600)]
Day = Annotated[date, Field(ge=date(2000, 1, 1), lt=date(2100, 1, 1))]


class UpdatePersonOut(Out):
    id: UUID
    name: str


class UpdateFeatureOut(Out):
    id: UUID
    name: str


class UpdateOut(Out):
    id: UUID
    person: UpdatePersonOut
    feature: UpdateFeatureOut
    headline: str
    detail: str
    created_at: datetime


class UpdateListOut(Out):
    updates: list[UpdateOut]
    has_more: bool
    next_offset_id: UUID | None


class CloseOut(Out):
    update: UpdateOut
    score: Annotated[int, Field(ge=0, le=100)]


class CloseListOut(Out):
    close: list[CloseOut]
