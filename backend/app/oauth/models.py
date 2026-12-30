from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    ARRAY,
    Boolean,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, Timestamped, link_in_organization, unique_in_organization


class Connection(Timestamped, Base):
    __tablename__ = "connections"
    __table_args__ = (
        unique_in_organization("connections"),
        ForeignKeyConstraint(
            ["organization_id", "user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_connections_membership",
            ondelete="CASCADE",
        ),
        UniqueConstraint("key_hash", name="uq_connections_key_hash"),
        Index("ix_connections_org_user", "organization_id", "user_id"),
    )

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[UUID] = mapped_column(nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    client_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    key_hash: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    removed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class OAuthClient(Timestamped, Base):
    __tablename__ = "oauth_clients"
    __table_args__ = (UniqueConstraint("client_id", name="uq_oauth_clients_client_id"),)

    client_id: Mapped[str] = mapped_column(Text, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    redirect_uris: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class OAuthRequest(Timestamped, Base):
    __tablename__ = "oauth_requests"
    __table_args__ = (
        UniqueConstraint("id_hash", name="uq_oauth_requests_id_hash"),
        Index("ix_oauth_requests_expires_at", "expires_at"),
    )

    id_hash: Mapped[str] = mapped_column(Text, nullable=False)
    client_id: Mapped[str] = mapped_column(Text, nullable=False)
    redirect_uri: Mapped[str] = mapped_column(Text, nullable=False)
    redirect_uri_given: Mapped[bool] = mapped_column(Boolean, nullable=False)
    state: Mapped[str | None] = mapped_column(Text, nullable=True)
    code_challenge: Mapped[str] = mapped_column(Text, nullable=False)
    resource: Mapped[str] = mapped_column(Text, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class OAuthCode(Timestamped, Base):
    __tablename__ = "oauth_codes"
    __table_args__ = (
        link_in_organization("oauth_codes", "connection_id", "connections", ondelete="CASCADE"),
        UniqueConstraint("code_hash", name="uq_oauth_codes_code_hash"),
        Index("ix_oauth_codes_connection", "connection_id"),
        Index("ix_oauth_codes_expires_at", "expires_at"),
    )

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    connection_id: Mapped[UUID] = mapped_column(
        nullable=False,
    )
    code_hash: Mapped[str] = mapped_column(Text, nullable=False)
    client_id: Mapped[str] = mapped_column(Text, nullable=False)
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    redirect_uri: Mapped[str] = mapped_column(Text, nullable=False)
    redirect_uri_given: Mapped[bool] = mapped_column(Boolean, nullable=False)
    code_challenge: Mapped[str] = mapped_column(Text, nullable=False)
    resource: Mapped[str] = mapped_column(Text, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class OAuthTokenRow(Timestamped, Base):
    __tablename__ = "oauth_tokens"
    __table_args__ = (
        link_in_organization("oauth_tokens", "connection_id", "connections", ondelete="CASCADE"),
        UniqueConstraint("access_hash", name="uq_oauth_tokens_access_hash"),
        UniqueConstraint("refresh_hash", name="uq_oauth_tokens_refresh_hash"),
        Index("ix_oauth_tokens_connection", "connection_id"),
        Index("ix_oauth_tokens_refresh_expires_at", "refresh_expires_at"),
    )

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    connection_id: Mapped[UUID] = mapped_column(
        nullable=False,
    )
    access_hash: Mapped[str] = mapped_column(Text, nullable=False)
    refresh_hash: Mapped[str] = mapped_column(Text, nullable=False)
    resource: Mapped[str] = mapped_column(Text, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    refresh_expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    replaced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
