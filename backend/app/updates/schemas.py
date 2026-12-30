from datetime import datetime
from uuid import UUID

from app.schemas import Out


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
