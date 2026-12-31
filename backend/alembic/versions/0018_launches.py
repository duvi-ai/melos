import sqlalchemy as sa

from alembic import op

revision: str = "0018"
down_revision: str | None = "0017"


def upgrade() -> None:
    op.create_table(
        "launches",
        sa.Column("id", sa.Uuid(), server_default=sa.text("uuidv7()"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("facts", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="launches_organization_id_fkey",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["created_by"], ["users.id"], name="launches_created_by_fkey", ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "id", name="uq_launches_org_id"),
    )
    op.create_index(
        "ix_launches_org_day_id",
        "launches",
        ["organization_id", sa.text("day DESC"), sa.text("id DESC")],
    )
    op.add_column("posts", sa.Column("launch_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "fk_posts_launch",
        "posts",
        "launches",
        ["organization_id", "launch_id"],
        ["organization_id", "id"],
        ondelete="SET NULL (launch_id)",
    )
    op.create_index(
        "ix_posts_launch",
        "posts",
        ["launch_id"],
        postgresql_where=sa.text("launch_id IS NOT NULL"),
    )
