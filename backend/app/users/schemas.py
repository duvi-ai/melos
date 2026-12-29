from typing import Annotated
from uuid import UUID

from pydantic import Field

from app.schemas import Body, Out

MAX_NAME_LENGTH = 80
MAX_TIME_ZONE_LENGTH = 64


class UserOut(Out):
    id: UUID
    email: str
    name: str
    time_zone: str


class MePatchIn(Body):
    name: Annotated[str, Field(min_length=1, max_length=MAX_NAME_LENGTH)] | None = None
    time_zone: Annotated[str, Field(min_length=1, max_length=MAX_TIME_ZONE_LENGTH)] | None = None
