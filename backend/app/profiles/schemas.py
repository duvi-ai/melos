from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import Field

from app.schemas import Body, Line, Out, Words
from app.users.schemas import MAX_NAME_LENGTH

MAX_ABOUT_LENGTH = 1000
MAX_SAMPLE_LENGTH = 3000


class ProfilePatchIn(Body):
    job_title: Annotated[Line, Field(min_length=1, max_length=MAX_NAME_LENGTH)] | None = None
    about: Annotated[str, Field(max_length=MAX_ABOUT_LENGTH)] | None = None
    banned_words: Words | None = None
    writes_posts: bool | None = None


class ProfileOut(Out):
    job_title: str
    about: str
    banned_words: list[str]
    writes_posts: bool


class VoiceSampleIn(Body):
    text: Annotated[str, Field(min_length=1, max_length=MAX_SAMPLE_LENGTH)]


class VoiceSampleOut(Out):
    id: UUID
    text: str
    created_at: datetime


class VoiceSampleListOut(Out):
    voice_samples: list[VoiceSampleOut]
