import sqlalchemy as sa

from alembic import op

revision: str = "0015"
down_revision: str | None = "0014"


def upgrade() -> None:
    op.add_column("posts", sa.Column("asked_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index(
        "ix_jobs_active_lock_key",
        "jobs",
        ["lock_key"],
        postgresql_where=sa.text("state IN ('waiting', 'running') AND lock_key IS NOT NULL"),
    )
    op.add_column(
        "agent_actions", sa.Column("undone_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.drop_constraint("ck_agent_actions_kind", "agent_actions", type_="check")
    op.create_check_constraint(
        "ck_agent_actions_kind",
        "agent_actions",
        "kind IN ('note_added', 'note_changed', 'note_forgotten', 'post_written', 'post_changed')",
    )
