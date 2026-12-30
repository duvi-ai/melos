from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import Field

from app.schemas import Body, Out

MAX_NOTE_LENGTH = 280


class NoteIn(Body):
    text: Annotated[str, Field(min_length=1, max_length=MAX_NOTE_LENGTH)]


class NoteOut(Out):
    id: UUID
    text: str
    created_at: datetime


class NoteListOut(Out):
    notes: list[NoteOut]
