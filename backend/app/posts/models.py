from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID

from pgvector.sqlalchemy import VECTOR
from sqlalchemy import (
    ARRAY,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, Timestamped, link_in_organization, unique_in_organization

PostState = Literal["planned", "question", "ready", "posted"]
Maker = Literal["person", "melos"]
EventKind = Literal[
    "planned", "moved", "copied", "posted", "not_posted", "deleted", "recovered", "comment_done"
]


class Post(Timestamped, Base):
    __tablename__ = "posts"
    __table_args__ = (
        unique_in_organization("posts"),
        link_in_organization("posts", "feature_id", "features", ondelete="SET NULL"),
        link_in_organization("posts", "launch_id", "launches", ondelete="SET NULL"),
        link_in_organization(
            "posts", "version_id", "post_versions", ondelete="SET NULL", use_alter=True
        ),
        CheckConstraint(
            "state IN ('planned', 'question', 'ready', 'posted')",
            name="ck_posts_state",
        ),
        Index("ix_posts_search", "search", postgresql_using="gin"),
        Index(
            "ix_posts_org_created_id",
            "organization_id",
            text("created_at DESC"),
            text("id DESC"),
        ),
        Index(
            "ix_posts_org_user_created_id",
            "organization_id",
            "user_id",
            text("created_at DESC"),
            text("id DESC"),
        ),
        Index(
            "ix_posts_org_day",
            "organization_id",
            "day",
            postgresql_where=text("day IS NOT NULL AND deleted_at IS NULL"),
        ),
        Index("ix_posts_version", "version_id"),
        Index("ix_posts_feature", "feature_id"),
        Index("ix_posts_launch", "launch_id", postgresql_where=text("launch_id IS NOT NULL")),
        Index(
            "ix_posts_org_unembedded",
            "organization_id",
            postgresql_where=text("embedding IS NULL AND version_id IS NOT NULL"),
        ),
    )

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    feature_id: Mapped[UUID | None]
    launch_id: Mapped[UUID | None]
    topic: Mapped[str] = mapped_column(Text, server_default=text("''"), nullable=False)
    angle: Mapped[str] = mapped_column(Text, server_default=text("''"), nullable=False)
    day: Mapped[date | None]
    day_reason: Mapped[str] = mapped_column(Text, server_default=text("''"), nullable=False)
    state: Mapped[PostState] = mapped_column(Text, server_default=text("'planned'"), nullable=False)
    question: Mapped[str | None] = mapped_column(Text)
    asked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    version_id: Mapped[UUID | None]
    edited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    posted_text: Mapped[str | None] = mapped_column(Text)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    embedding: Mapped[list[float] | None] = mapped_column(VECTOR, deferred=True)
    search: Mapped[str] = mapped_column(
        TSVECTOR, server_default=text("''::tsvector"), nullable=False, deferred=True
    )


class PostVersion(Timestamped, Base):
    __tablename__ = "post_versions"
    __table_args__ = (
        unique_in_organization("post_versions"),
        link_in_organization("post_versions", "post_id", "posts", ondelete="CASCADE"),
        CheckConstraint("made_by IN ('person', 'melos')", name="ck_post_versions_made_by"),
        UniqueConstraint("post_id", "number", name="uq_post_versions_post_number"),
    )

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    post_id: Mapped[UUID] = mapped_column(
        nullable=False,
    )
    number: Mapped[int] = mapped_column(nullable=False)
    media_ids: Mapped[list[UUID]] = mapped_column(
        ARRAY(Uuid), server_default=text("'{}'::uuid[]"), nullable=False
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    made_by: Mapped[Maker] = mapped_column(Text, nullable=False)
    request: Mapped[str | None] = mapped_column(Text)
    based_on: Mapped[int | None]


class PostEvent(Timestamped, Base):
    __tablename__ = "post_events"
    __table_args__ = (
        link_in_organization("post_events", "post_id", "posts", ondelete="CASCADE"),
        CheckConstraint(
            "kind IN ('planned', 'moved', 'copied', 'posted', 'not_posted', 'deleted', "
            "'recovered', 'comment_done')",
            name="ck_post_events_kind",
        ),
        Index(
            "ix_post_events_post_org_created_id",
            "post_id",
            "organization_id",
            "created_at",
            "id",
        ),
    )

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    post_id: Mapped[UUID] = mapped_column(
        nullable=False,
    )
    user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    kind: Mapped[EventKind] = mapped_column(Text, nullable=False)
    detail: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)


class PostUpdate(Timestamped, Base):
    __tablename__ = "post_updates"
    __table_args__ = (
        link_in_organization("post_updates", "post_id", "posts", ondelete="CASCADE"),
        link_in_organization("post_updates", "update_id", "updates", ondelete="CASCADE"),
        UniqueConstraint("post_id", "update_id", name="uq_post_updates_post_update"),
        Index("ix_post_updates_update", "update_id"),
    )

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    post_id: Mapped[UUID] = mapped_column(
        nullable=False,
    )
    update_id: Mapped[UUID] = mapped_column(
        nullable=False,
    )
