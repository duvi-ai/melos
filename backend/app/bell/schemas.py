from datetime import datetime
from uuid import UUID

from app.schemas import Out
from app.users.schemas import PersonOut


class BellPostOut(Out):
    id: UUID
    topic: str
    is_own: bool


class BellEntryOut(Out):
    id: UUID
    thread_id: UUID | None
    author: PersonOut | None
    text: str
    is_reply: bool
    is_question: bool
    created_at: datetime
    post: BellPostOut


class BellOut(Out):
    entries: list[BellEntryOut]
    opened_at: datetime | None
    has_more: bool
    next_offset_id: UUID | None
