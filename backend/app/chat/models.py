from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pgvector.sqlalchemy import VECTOR
from sqlalchemy import (
    CheckConstraint,
    Computed,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, Timestamped, link_in_organization, unique_in_organization

MessageRole = Literal["person", "agent"]
ActionKind = Literal[
    "note_added",
    "note_changed",
    "note_forgotten",
    "post_written",
    "post_changed",
    "post_planned",
    "post_moved",
    "launch_added",
    "changed",
]

_SEARCH_EXPR = "to_tsvector('simple', text) || to_tsvector('english', text)"


class Message(Timestamped, Base):
    __tablename__ = "messages"
    __table_args__ = (
        unique_in_organization("messages"),
        ForeignKeyConstraint(
            ["organization_id", "user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_messages_membership",
            ondelete="CASCADE",
        ),
        link_in_organization("messages", "post_id", "posts", ondelete="SET NULL"),
        link_in_organization("messages", "reply_id", "messages", ondelete="SET NULL"),
        CheckConstraint("role IN ('person', 'agent')", name="ck_messages_role"),
        Index("ix_messages_org_user_id", "organization_id", "user_id", "id"),
        Index("ix_messages_post", "post_id", postgresql_where=text("post_id IS NOT NULL")),
        Index("ix_messages_reply", "reply_id", postgresql_where=text("reply_id IS NOT NULL")),
        Index(
            "ix_messages_waiting",
            "organization_id",
            "user_id",
            postgresql_where=text("role = 'person' AND reply_id IS NULL"),
        ),
        Index(
            "uq_messages_send_key",
            "organization_id",
            "user_id",
            "send_key",
            unique=True,
            postgresql_where=text("send_key IS NOT NULL"),
        ),
        Index("ix_messages_search", "search", postgresql_using="gin"),
        Index(
            "ix_messages_org_unembedded",
            "organization_id",
            "created_at",
            postgresql_where=text("embedding IS NULL"),
        ),
    )

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[UUID] = mapped_column(nullable=False)
    role: Mapped[MessageRole] = mapped_column(Text, nullable=False)
    post_id: Mapped[UUID | None]
    reply_id: Mapped[UUID | None]
    send_key: Mapped[UUID | None]
    refused: Mapped[bool] = mapped_column(server_default=text("false"), nullable=False)
    steps: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, server_default=text("'[]'::jsonb"), nullable=False, deferred=True
    )
    embedding: Mapped[list[float] | None] = mapped_column(VECTOR, deferred=True)
    search: Mapped[str] = mapped_column(
        TSVECTOR, Computed(_SEARCH_EXPR, persisted=True), nullable=False, deferred=True
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)


class AgentAction(Timestamped, Base):
    __tablename__ = "agent_actions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_agent_actions_membership",
            ondelete="CASCADE",
        ),
        link_in_organization("agent_actions", "message_id", "messages", ondelete="SET NULL"),
        CheckConstraint(
            "kind IN ('note_added', 'note_changed', 'note_forgotten', 'post_written', "
            "'post_changed', 'post_planned', 'post_moved', 'launch_added', 'changed')",
            name="ck_agent_actions_kind",
        ),
        UniqueConstraint("key", name="uq_agent_actions_key"),
        Index("ix_agent_actions_org_user", "organization_id", "user_id"),
        Index("ix_agent_actions_message", "message_id"),
    )

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[UUID] = mapped_column(nullable=False)
    message_id: Mapped[UUID | None]
    key: Mapped[str] = mapped_column(Text, nullable=False)
    kind: Mapped[ActionKind] = mapped_column(Text, nullable=False)
    target_id: Mapped[UUID] = mapped_column(nullable=False)
    before: Mapped[dict[str, Any] | None] = mapped_column(JSONB(none_as_null=True))
    after: Mapped[dict[str, Any] | None] = mapped_column(JSONB(none_as_null=True))
    undone_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
