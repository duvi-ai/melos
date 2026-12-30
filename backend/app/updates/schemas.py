from datetime import date, datetime
from typing import Annotated
from uuid import UUID

from pydantic import Field

from app.schemas import Out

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
