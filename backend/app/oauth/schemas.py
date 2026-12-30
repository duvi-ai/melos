from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import Field

from app.schemas import Body, Out

MAX_CONNECTION_NAME_LENGTH = 80


class ConnectionCreateIn(Body):
    name: Annotated[str, Field(min_length=1, max_length=MAX_CONNECTION_NAME_LENGTH)]


class ConnectionPatchIn(Body):
    name: Annotated[str, Field(min_length=1, max_length=MAX_CONNECTION_NAME_LENGTH)]


class ConnectionOut(Out):
    id: UUID
    name: str
    last_used_at: datetime | None
    created_at: datetime


class ConnectionCreatedOut(ConnectionOut):
    key: str


class ConnectionListOut(Out):
    connections: list[ConnectionOut]
