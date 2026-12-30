from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, Field

from app.schemas import Body, Line, Out

MAX_NAME_LENGTH = 80
MAX_TIME_ZONE_LENGTH = 64
MAX_EMAIL_LENGTH = 254


def _clean_email(value: str) -> str:
    cleaned = value.strip().lower()
    local, _, domain = cleaned.partition("@")
    labels = domain.split(".")
    if (
        not local
        or "@" in domain
        or len(labels) < 2
        or not all(labels)
        or any(char.isspace() for char in cleaned)
    ):
        raise ValueError("Enter a valid email address")
    return cleaned


Email = Annotated[
    Line,
    Field(min_length=3, max_length=MAX_EMAIL_LENGTH),
    AfterValidator(_clean_email),
]


class UserOut(Out):
    id: UUID
    email: str
    name: str
    time_zone: str


class MePatchIn(Body):
    name: Annotated[Line, Field(min_length=1, max_length=MAX_NAME_LENGTH)] | None = None
    time_zone: Annotated[str, Field(min_length=1, max_length=MAX_TIME_ZONE_LENGTH)] | None = None
