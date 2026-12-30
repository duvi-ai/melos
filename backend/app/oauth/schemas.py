from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import Field

from app.schemas import Body, Line, Out

MAX_CONNECTION_NAME_LENGTH = 80


class ConnectionIn(Body):
    name: Annotated[Line, Field(min_length=1, max_length=MAX_CONNECTION_NAME_LENGTH)]


class ConnectionOut(Out):
    id: UUID
    name: str
    last_used_at: datetime | None
    created_at: datetime


class ConnectionCreatedOut(ConnectionOut):
    key: str


class ConnectionListOut(Out):
    connections: list[ConnectionOut]


class RequestOrganizationOut(Out):
    id: UUID
    name: str


class RequestOut(Out):
    client_name: str
    client_host: str
    redirect_host: str
    organizations: list[RequestOrganizationOut]


class AnswerIn(Body):
    organization_id: UUID | None


class AnswerOut(Out):
    redirect_to: str
