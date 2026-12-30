from datetime import datetime
from typing import Literal
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, Timestamped

ReactionKind = Literal["thumbs_up", "heart", "laugh", "party", "eyes"]


class Comment(Timestamped, Base):
    __tablename__ = "comments"
    __table_args__ = (
        Index(
            "ix_comments_org_post_created_id",
            "organization_id",
            "post_id",
            text("created_at DESC"),
            text("id DESC"),
        ),
        Index(
            "ix_comments_parent_created_id",
            "parent_id",
            "created_at",
            "id",
            postgresql_where=text("parent_id IS NOT NULL"),
        ),
    )

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    post_id: Mapped[UUID] = mapped_column(
        ForeignKey("posts.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    parent_id: Mapped[UUID | None] = mapped_column(ForeignKey("comments.id", ondelete="CASCADE"))
    text: Mapped[str] = mapped_column(Text, nullable=False)
    quote: Mapped[str | None] = mapped_column(Text)
    quote_start: Mapped[int | None]
    version_number: Mapped[int | None]
    edited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    done_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    done_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))


class CommentReaction(Timestamped, Base):
    __tablename__ = "comment_reactions"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('thumbs_up', 'heart', 'laugh', 'party', 'eyes')",
            name="ck_comment_reactions_kind",
        ),
        UniqueConstraint(
            "comment_id", "user_id", "kind", name="uq_comment_reactions_comment_user_kind"
        ),
    )

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    comment_id: Mapped[UUID] = mapped_column(
        ForeignKey("comments.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    kind: Mapped[ReactionKind] = mapped_column(Text, nullable=False)
