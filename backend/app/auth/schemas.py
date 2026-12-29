from datetime import datetime
from typing import Annotated

from pydantic import Field, field_validator

from app.schemas import Body, Out
from app.users.schemas import UserOut

MAX_EMAIL_LENGTH = 254
MAX_TOKEN_LENGTH = 256


class LinkRequestIn(Body):
    email: Annotated[str, Field(min_length=3, max_length=MAX_EMAIL_LENGTH)]

    @field_validator("email")
    @classmethod
    def check_email(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if any(char.isspace() for char in cleaned):
            raise ValueError("Enter a valid email address")
        local, sep, domain = cleaned.partition("@")
        if (
            not sep
            or not local
            or not domain
            or "@" in domain
            or "." not in domain
            or domain.startswith(".")
            or domain.endswith(".")
            or ".." in domain
        ):
            raise ValueError("Enter a valid email address")
        return cleaned


class SessionCreateIn(Body):
    token: Annotated[str, Field(min_length=1, max_length=MAX_TOKEN_LENGTH)]


class SessionOut(Out):
    token: str
    expires_at: datetime
    user: UserOut
