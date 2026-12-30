import sqlalchemy as sa
from pgvector.sqlalchemy import VECTOR
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR

from alembic import op

revision: str = "0013"
down_revision: str | None = "0012"

_SEARCH_EXPR = "to_tsvector('simple', text) || to_tsvector('english', text)"


def _shared_columns() -> list[sa.Column]:
    return [
        sa.Column("id", sa.Uuid(), server_default=sa.text("uuidv7()"), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
    ]


def _shared_links(table: str) -> list[sa.Constraint]:
    return [
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["organization_id", "user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name=f"fk_{table}_membership",
            ondelete="CASCADE",
        ),
    ]


def upgrade() -> None:
    op.create_table(
        "messages",
        *_shared_columns(),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("post_id", sa.Uuid(), nullable=True),
        sa.Column("reply_id", sa.Uuid(), nullable=True),
        sa.Column("refused", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("steps", JSONB(), server_default=sa.text("'[]'::jsonb"), nullable=False),
        sa.Column("embedding", VECTOR(), nullable=True),
        sa.Column("search", TSVECTOR(), sa.Computed(_SEARCH_EXPR, persisted=True), nullable=False),
        *_shared_links("messages"),
        sa.UniqueConstraint("organization_id", "id", name="uq_messages_org_id"),
        sa.ForeignKeyConstraint(
            ["organization_id", "post_id"],
            ["posts.organization_id", "posts.id"],
            name="fk_messages_post",
            ondelete="SET NULL (post_id)",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "reply_id"],
            ["messages.organization_id", "messages.id"],
            name="fk_messages_reply",
            ondelete="SET NULL (reply_id)",
        ),
        sa.CheckConstraint("role IN ('person', 'agent')", name="ck_messages_role"),
    )
    op.create_index("ix_messages_org_user_id", "messages", ["organization_id", "user_id", "id"])
    op.create_index(
        "ix_messages_post",
        "messages",
        ["post_id"],
        postgresql_where=sa.text("post_id IS NOT NULL"),
    )
    op.create_index(
        "ix_messages_reply",
        "messages",
        ["reply_id"],
        postgresql_where=sa.text("reply_id IS NOT NULL"),
    )
    op.create_index(
        "ix_messages_waiting",
        "messages",
        ["organization_id", "user_id"],
        postgresql_where=sa.text("role = 'person' AND reply_id IS NULL"),
    )
    op.create_index("ix_messages_search", "messages", ["search"], postgresql_using="gin")
    op.create_index(
        "ix_messages_org_unembedded",
        "messages",
        ["organization_id", "created_at"],
        postgresql_where=sa.text("embedding IS NULL"),
    )

    op.create_table(
        "agent_actions",
        *_shared_columns(),
        sa.Column("message_id", sa.Uuid(), nullable=True),
        sa.Column("key", sa.Text(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("target_id", sa.Uuid(), nullable=False),
        sa.Column("before", JSONB(), nullable=True),
        sa.Column("after", JSONB(), nullable=True),
        *_shared_links("agent_actions"),
        sa.ForeignKeyConstraint(
            ["organization_id", "message_id"],
            ["messages.organization_id", "messages.id"],
            name="fk_agent_actions_message",
            ondelete="SET NULL (message_id)",
        ),
        sa.UniqueConstraint("key", name="uq_agent_actions_key"),
        sa.CheckConstraint(
            "kind IN ('note_added', 'note_changed', 'note_forgotten')",
            name="ck_agent_actions_kind",
        ),
    )
    op.create_index("ix_agent_actions_org_user", "agent_actions", ["organization_id", "user_id"])
    op.create_index("ix_agent_actions_message", "agent_actions", ["message_id"])

    op.add_column(
        "memberships",
        sa.Column("chat_summary", sa.Text(), server_default=sa.text("''"), nullable=False),
    )
    op.add_column("memberships", sa.Column("chat_summary_until", sa.Uuid(), nullable=True))
    op.add_column(
        "memberships", sa.Column("chat_opened_at", sa.DateTime(timezone=True), nullable=True)
    )
