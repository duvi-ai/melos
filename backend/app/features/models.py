from uuid import UUID

from pgvector.sqlalchemy import VECTOR
from sqlalchemy import ForeignKey, Index, Integer, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, Timestamped, unique_in_organization


class Feature(Timestamped, Base):
    __tablename__ = "features"
    __table_args__ = (
        unique_in_organization("features"),
        UniqueConstraint("organization_id", "name_key", name="uq_features_org_name_key"),
        Index("ix_features_org_updated", "organization_id", "updated_at", "id"),
    )

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    name_key: Mapped[str] = mapped_column(Text, nullable=False)
    embedding_average: Mapped[list[float] | None] = mapped_column(
        VECTOR, nullable=True, deferred=True
    )
    embedding_count: Mapped[int] = mapped_column(
        Integer,
        server_default=text("0"),
        default=0,
        nullable=False,
    )
