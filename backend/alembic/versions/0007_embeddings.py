import sqlalchemy as sa
from pgvector.sqlalchemy import VECTOR

from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"


def upgrade() -> None:
    op.create_table(
        "embedding_model",
        sa.Column("only_row", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.CheckConstraint("only_row", name="ck_embedding_model_only_row"),
        sa.PrimaryKeyConstraint("only_row"),
    )
    op.add_column("updates", sa.Column("embedding", VECTOR(), nullable=True))
    op.create_index(
        "ix_updates_org_unembedded",
        "updates",
        ["organization_id", "created_at"],
        postgresql_where=sa.text("embedding IS NULL"),
    )
    for table in ("organizations", "features"):
        op.add_column(table, sa.Column("embedding_average", VECTOR(), nullable=True))
        op.add_column(
            table,
            sa.Column("embedding_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        )
    op.execute(
        "INSERT INTO jobs (id, kind, lane, organization_id, payload) "
        "SELECT gen_random_uuid(), 'search.embed', 'write', organization_id, "
        "jsonb_build_object('update_id', id) FROM updates"
    )
