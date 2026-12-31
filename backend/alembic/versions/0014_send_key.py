import sqlalchemy as sa

from alembic import op

revision: str = "0014"
down_revision: str | None = "0013"


def upgrade() -> None:
    op.add_column("messages", sa.Column("send_key", sa.Uuid(), nullable=True))
    op.create_index(
        "uq_messages_send_key",
        "messages",
        ["organization_id", "user_id", "send_key"],
        unique=True,
        postgresql_where=sa.text("send_key IS NOT NULL"),
    )
