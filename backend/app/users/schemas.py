from functools import cache
from typing import Annotated
from uuid import UUID
from zoneinfo import available_timezones

from pydantic import AfterValidator, Field

from app.schemas import Body, Line, Out

MAX_NAME_LENGTH = 80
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


@cache
def _time_zones() -> frozenset[str]:
    return frozenset(available_timezones())


def _known_time_zone(value: str) -> str:
    if value not in _time_zones():
        raise ValueError("Choose a time zone from the list")
    return value


Email = Annotated[
    Line,
    Field(min_length=3, max_length=MAX_EMAIL_LENGTH),
    AfterValidator(_clean_email),
]
TimeZone = Annotated[str, AfterValidator(_known_time_zone)]


class PersonOut(Out):
    id: UUID
    name: str


class UserOut(Out):
    id: UUID
    email: str
    name: str
    time_zone: str


class MePatchIn(Body):
    name: Annotated[Line, Field(min_length=1, max_length=MAX_NAME_LENGTH)] | None = None
    time_zone: TimeZone | None = None
