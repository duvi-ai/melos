from datetime import datetime
from enum import StrEnum
from typing import Literal
from uuid import UUID

from pgvector.sqlalchemy import VECTOR
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, Timestamped, link_in_organization, unique_in_organization

RoleName = Literal["member", "lead", "admin", "owner"]


class Role(StrEnum):
    MEMBER = "member"
    LEAD = "lead"
    ADMIN = "admin"
    OWNER = "owner"


ROLE_ORDER: dict[Role, int] = {
    Role.MEMBER: 0,
    Role.LEAD: 1,
    Role.ADMIN: 2,
    Role.OWNER: 3,
}


class Organization(Timestamped, Base):
    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(Text, nullable=False)
    time_zone: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        server_default=text("'UTC'"),
        default="UTC",
    )
    writing_rules: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        server_default=text("''"),
        default="",
    )
    private_words: Mapped[list[str]] = mapped_column(
        ARRAY(Text),
        nullable=False,
        server_default=text("'{}'::text[]"),
        default=list,
    )
    embedding_average: Mapped[list[float] | None] = mapped_column(
        VECTOR, nullable=True, deferred=True
    )
    embedding_count: Mapped[int] = mapped_column(
        Integer,
        server_default=text("0"),
        default=0,
        nullable=False,
    )


class Team(Timestamped, Base):
    __tablename__ = "teams"
    __table_args__ = (
        unique_in_organization("teams"),
        Index("ix_teams_org_name", "organization_id", "name"),
    )

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)


class Membership(Timestamped, Base):
    __tablename__ = "memberships"
    __table_args__ = (
        link_in_organization("memberships", "team_id", "teams", ondelete="SET NULL"),
        CheckConstraint(
            "role IN ('member', 'lead', 'admin', 'owner')",
            name="ck_memberships_role",
        ),
        UniqueConstraint("organization_id", "user_id", name="uq_memberships_org_user"),
        Index("ix_memberships_org_created_user", "organization_id", "created_at", "user_id"),
        Index("ix_memberships_team", "team_id"),
        Index("ix_memberships_user_id", "user_id"),
    )

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    role: Mapped[RoleName] = mapped_column(Text, nullable=False)
    team_id: Mapped[UUID | None] = mapped_column(
        nullable=True,
    )
    job_title: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        server_default=text("''"),
        default="",
    )
    about: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        server_default=text("''"),
        default="",
    )
    banned_words: Mapped[list[str]] = mapped_column(
        ARRAY(Text),
        nullable=False,
        server_default=text("'{}'::text[]"),
        default=list,
    )
    writes_posts: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=text("true"),
        default=True,
    )
    chat_summary: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("''"), deferred=True
    )
    chat_summary_until: Mapped[UUID | None]
    chat_opened_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    bell_opened_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )


class Invite(Timestamped, Base):
    __tablename__ = "invites"
    __table_args__ = (
        link_in_organization("invites", "team_id", "teams", ondelete="SET NULL"),
        CheckConstraint("email = lower(email)", name="ck_invites_email_lower"),
        CheckConstraint(
            "role IN ('member', 'lead', 'admin', 'owner')",
            name="ck_invites_role",
        ),
        UniqueConstraint("token_hash", name="uq_invites_token_hash"),
        Index("ix_invites_team", "team_id"),
        Index(
            "uq_invites_org_email_pending",
            "organization_id",
            "email",
            unique=True,
            postgresql_where=text("accepted_at IS NULL"),
        ),
    )

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    email: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[RoleName] = mapped_column(Text, nullable=False)
    team_id: Mapped[UUID | None] = mapped_column(
        nullable=True,
    )
    invited_by: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    token_hash: Mapped[str | None] = mapped_column(Text, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
