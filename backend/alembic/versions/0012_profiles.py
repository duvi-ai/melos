import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY

from alembic import op

revision: str = "0012"
down_revision: str | None = "0011"


def _create_private_table(name: str) -> None:
    op.create_table(
        name,
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("id", sa.Uuid(), server_default=sa.text("uuidv7()"), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["organization_id", "user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name=f"fk_{name}_membership",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(f"ix_{name}_org_user", name, ["organization_id", "user_id"])


def upgrade() -> None:
    op.add_column(
        "memberships",
        sa.Column("about", sa.Text(), server_default=sa.text("''"), nullable=False),
    )
    op.add_column(
        "memberships",
        sa.Column(
            "banned_words", ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False
        ),
    )
    op.add_column(
        "memberships",
        sa.Column("writes_posts", sa.Boolean(), server_default=sa.text("true"), nullable=False),
    )
    _create_private_table("voice_samples")
    _create_private_table("notes")
