from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, Timestamped


class Job(Timestamped, Base):
    __tablename__ = "jobs"
    __table_args__ = (
        CheckConstraint("lane IN ('now', 'mail', 'write', 'plan')", name="ck_jobs_lane"),
        CheckConstraint(
            "state IN ('waiting', 'running', 'done', 'stopped')",
            name="ck_jobs_state",
        ),
        UniqueConstraint("once_key", name="uq_jobs_once_key"),
        Index(
            "ix_jobs_waiting_lane_run_at",
            "lane",
            "run_at",
            postgresql_where=text("state = 'waiting'"),
        ),
        Index(
            "ix_jobs_running_held_until",
            "held_until",
            postgresql_where=text("state = 'running'"),
        ),
        Index(
            "ix_jobs_active_lock_key",
            "lock_key",
            postgresql_where=text("state IN ('waiting', 'running') AND lock_key IS NOT NULL"),
        ),
        Index(
            "uq_jobs_running_lock_key",
            "lock_key",
            unique=True,
            postgresql_where=text("state = 'running' AND lock_key IS NOT NULL"),
        ),
    )

    kind: Mapped[str] = mapped_column(Text, nullable=False)
    lane: Mapped[str] = mapped_column(Text, nullable=False)
    organization_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE", name="fk_jobs_organization_id"),
        nullable=True,
    )
    user_id: Mapped[UUID | None] = mapped_column(nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
        default=dict,
    )
    state: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        server_default=text("'waiting'"),
        default="waiting",
    )
    run_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    attempts: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default=text("0"),
        default=0,
    )
    held_by: Mapped[str | None] = mapped_column(Text, nullable=True)
    held_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    lock_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    once_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
