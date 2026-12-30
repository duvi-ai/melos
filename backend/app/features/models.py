from uuid import UUID

from sqlalchemy import ForeignKey, Index, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, Timestamped


class Feature(Timestamped, Base):
    __tablename__ = "features"
    __table_args__ = (
        UniqueConstraint("organization_id", "name_key", name="uq_features_org_name_key"),
        Index("ix_features_org_updated", "organization_id", "updated_at", "id"),
    )

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    name_key: Mapped[str] = mapped_column(Text, nullable=False)
