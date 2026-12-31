from datetime import date
from uuid import UUID

from sqlalchemy import ForeignKey, Index, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, Timestamped, unique_in_organization


class Launch(Timestamped, Base):
    __tablename__ = "launches"
    __table_args__ = (
        unique_in_organization("launches"),
        Index("ix_launches_org_day_id", "organization_id", text("day DESC"), text("id DESC")),
    )

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    created_by: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    day: Mapped[date]
    facts: Mapped[str] = mapped_column(Text, nullable=False)
