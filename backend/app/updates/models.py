from uuid import UUID

from pgvector.sqlalchemy import VECTOR
from sqlalchemy import Computed, ForeignKey, Index, Text, text
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, Timestamped, link_in_organization, unique_in_organization

_SEARCH_EXPR = (
    "setweight(to_tsvector('simple', headline), 'A') "
    "|| setweight(to_tsvector('english', headline), 'A') "
    "|| setweight(to_tsvector('simple', detail), 'B') "
    "|| setweight(to_tsvector('english', detail), 'B')"
)


class Update(Timestamped, Base):
    __tablename__ = "updates"
    __table_args__ = (
        unique_in_organization("updates"),
        link_in_organization("updates", "connection_id", "connections", ondelete="SET NULL"),
        link_in_organization("updates", "feature_id", "features", ondelete="RESTRICT"),
        Index("ix_updates_search", "search", postgresql_using="gin"),
        Index(
            "ix_updates_org_created_id",
            "organization_id",
            text("created_at DESC"),
            text("id DESC"),
        ),
        Index(
            "ix_updates_feature_org_created_id",
            "feature_id",
            "organization_id",
            "created_at",
            "id",
        ),
        Index("ix_updates_connection", "connection_id"),
        Index(
            "ix_updates_org_user_created_id",
            "organization_id",
            "user_id",
            text("created_at DESC"),
            text("id DESC"),
        ),
        Index(
            "ix_updates_org_unembedded",
            "organization_id",
            "created_at",
            postgresql_where=text("embedding IS NULL"),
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
    connection_id: Mapped[UUID | None] = mapped_column(
        nullable=True,
    )
    feature_id: Mapped[UUID] = mapped_column(
        nullable=False,
    )
    headline: Mapped[str] = mapped_column(Text, nullable=False)
    detail: Mapped[str] = mapped_column(Text, server_default=text("''"), nullable=False)
    embedding: Mapped[list[float] | None] = mapped_column(VECTOR, nullable=True, deferred=True)
    search: Mapped[str] = mapped_column(
        TSVECTOR,
        Computed(_SEARCH_EXPR, persisted=True),
        nullable=False,
    )
