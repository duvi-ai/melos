from datetime import datetime
from typing import Annotated, Literal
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


class ConnectOrganizationOut(Out):
    id: UUID
    name: str


class ConnectRequestOut(Out):
    client_id: str
    client_name: str
    client_host: str
    scope: str
    expires_at: datetime
    organizations: list[ConnectOrganizationOut]


class ConnectDecisionIn(Body):
    action: Literal["allow", "cancel"]
    organization_id: UUID | None = None


class ConnectDecisionOut(Out):
    redirect_to: str
