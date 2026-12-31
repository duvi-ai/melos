from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas import Body, Out

MAX_MESSAGE_LENGTH = 4000


class Source(BaseModel):
    url: str
    title: str


class Call(BaseModel):
    name: str
    arguments: dict[str, Any]
    result: str
    sources: list[Source] = []
    suggestions: str = ""


class Step(BaseModel):
    text: str
    calls: Annotated[list[Call], Field(min_length=1)]


class MessageIn(Body):
    text: Annotated[str, Field(min_length=1, max_length=MAX_MESSAGE_LENGTH)]
    post_id: UUID | None = None
    send_key: UUID | None = None


class ActionOut(Out):
    id: UUID
    kind: Literal[
        "note_added",
        "note_changed",
        "note_forgotten",
        "post_written",
        "post_changed",
        "post_planned",
        "post_moved",
        "launch_added",
        "changed",
    ]
    target_id: UUID
    before: dict[str, Any] | None
    after: dict[str, Any] | None
    undone_at: datetime | None


class MessageOut(Out):
    id: UUID
    role: Literal["person", "agent"]
    text: str
    reply_id: UUID | None
    failed: bool
    actions: list[ActionOut]
    sources: list[Source]
    suggestions: list[str]
    created_at: datetime


class MessageListOut(Out):
    messages: list[MessageOut]
    opened_at: datetime | None
    has_more: bool
    next_offset_id: UUID | None


class Thinking(BaseModel):
    kind: Literal["thought", "step"]
    text: str


class WritingOut(Out):
    message_id: UUID
    number: int
    doing: str | None
    text: str
    thinking: list[Thinking]
    seconds: int


class WritingNowOut(Out):
    writing: WritingOut | None
