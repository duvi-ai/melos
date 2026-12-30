from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field

from app.schemas import Body, Line, Out
from app.users.schemas import MAX_NAME_LENGTH, MAX_TIME_ZONE_LENGTH, Email, UserOut

MAX_WRITING_RULES_LENGTH = 2000
MAX_PRIVATE_WORDS = 100
MAX_WORD_LENGTH = 60
MAX_TOKEN_LENGTH = 256

RoleLiteral = Literal["member", "lead", "admin", "owner"]
PrivateWord = Annotated[Line, Field(min_length=1, max_length=MAX_WORD_LENGTH)]


class MyOrganizationOut(Out):
    id: UUID
    name: str
    time_zone: str
    role: RoleLiteral
    job_title: str


class MeOut(Out):
    id: UUID
    email: str
    name: str
    time_zone: str
    organizations: list[MyOrganizationOut]


class OrganizationCreateIn(Body):
    name: Annotated[Line, Field(min_length=1, max_length=MAX_NAME_LENGTH)]
    time_zone: Annotated[str, Field(min_length=1, max_length=MAX_TIME_ZONE_LENGTH)] = "UTC"


class OrganizationPatchIn(Body):
    name: Annotated[Line, Field(min_length=1, max_length=MAX_NAME_LENGTH)] | None = None
    time_zone: Annotated[str, Field(min_length=1, max_length=MAX_TIME_ZONE_LENGTH)] | None = None
    writing_rules: Annotated[str, Field(max_length=MAX_WRITING_RULES_LENGTH)] | None = None
    private_words: Annotated[list[PrivateWord], Field(max_length=MAX_PRIVATE_WORDS)] | None = None


class OrganizationDeleteIn(Body):
    name: Annotated[Line, Field(min_length=1, max_length=MAX_NAME_LENGTH)]


class OrganizationOut(Out):
    id: UUID
    name: str
    time_zone: str
    writing_rules: str
    private_words: list[str]
    role: RoleLiteral
    created_at: datetime


class TeamIn(Body):
    name: Annotated[Line, Field(min_length=1, max_length=MAX_NAME_LENGTH)]


class TeamOut(Out):
    id: UUID
    name: str
    created_at: datetime


class TeamListOut(Out):
    teams: list[TeamOut]


class MemberPatchIn(Body):
    role: RoleLiteral | None = None
    team_id: UUID | None = None
    job_title: Annotated[Line, Field(max_length=MAX_NAME_LENGTH)] | None = None


class MemberOut(Out):
    user_id: UUID
    email: str
    name: str
    role: RoleLiteral
    team_id: UUID | None
    job_title: str
    created_at: datetime


class MemberListOut(Out):
    members: list[MemberOut]
    has_more: bool
    next_offset_id: UUID | None


class InviteCreateIn(Body):
    email: Email
    role: RoleLiteral = "member"
    team_id: UUID | None = None


class InviteTokenIn(Body):
    token: Annotated[str, Field(min_length=1, max_length=MAX_TOKEN_LENGTH)]


class InviteOut(Out):
    id: UUID
    email: str
    role: RoleLiteral
    team_id: UUID | None
    expires_at: datetime | None
    created_at: datetime


class InviteListOut(Out):
    invites: list[InviteOut]


class InviteLookOut(Out):
    organization_name: str
    invited_by_name: str | None
    email: str
    role: RoleLiteral


class InviteAcceptOut(Out):
    token: str
    expires_at: datetime
    user: UserOut
    organization: MyOrganizationOut
