from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, Field, StringConstraints

from app.features.schemas import FeatureNameOut
from app.schemas import Body, Day, Line, Out
from app.users.schemas import PersonOut

MAX_SAVED_LENGTH = 10_000
MOST_UPDATES = 25

PostState = Literal["planned", "question", "ready", "posted"]
Maker = Literal["person", "melos"]
HistoryKind = Literal[
    "version",
    "planned",
    "moved",
    "copied",
    "posted",
    "not_posted",
    "deleted",
    "recovered",
    "comment_done",
]
Topic = Annotated[Line, Field(max_length=80)]


class PostCreateIn(Body):
    topic: Topic = ""
    day: Day | None = None
    update_ids: list[UUID] = Field(default_factory=list, max_length=MOST_UPDATES)


class PostPatchIn(Body):
    topic: Topic = ""
    day: Day | None = None


class SeenVersionIn(Body):
    version_id: UUID
    updated_at: AwareDatetime


class PostTextIn(Body):
    text: Annotated[str, StringConstraints(strip_whitespace=False, max_length=MAX_SAVED_LENGTH)]
    based_on: SeenVersionIn | None


class PostRowOut(Out):
    id: UUID
    person: PersonOut
    feature: FeatureNameOut | None
    topic: str
    day: date | None
    state: PostState
    posted_at: datetime | None
    created_at: datetime


class PostListOut(Out):
    posts: list[PostRowOut]
    has_more: bool
    next_offset_id: UUID | None


class PostUpdateOut(Out):
    id: UUID
    headline: str


class VersionOut(Out):
    id: UUID
    number: int
    text: str
    updated_at: datetime


class PostOut(PostRowOut):
    angle: str
    day_reason: str
    question: str | None
    version: VersionOut | None
    updates: list[PostUpdateOut]
    deleted_at: datetime | None


class HistoryEntryOut(Out):
    id: UUID
    kind: HistoryKind
    created_at: datetime
    version_number: int | None
    text: str | None
    made_by: Maker | None
    request: str | None
    based_on: int | None
    user_id: UUID | None
    from_day: date | None
    to_day: date | None


class HistoryOut(Out):
    history: list[HistoryEntryOut]
    has_more: bool
    next_offset_id: UUID | None
