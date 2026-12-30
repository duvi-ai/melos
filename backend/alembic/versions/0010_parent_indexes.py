import sqlalchemy as sa

from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"

TABLES = (
    "comment_reactions",
    "comments",
    "connections",
    "features",
    "invites",
    "jobs",
    "login_links",
    "memberships",
    "model_calls",
    "oauth_clients",
    "oauth_codes",
    "oauth_requests",
    "oauth_tokens",
    "organizations",
    "post_events",
    "post_updates",
    "post_versions",
    "posts",
    "sessions",
    "teams",
    "updates",
    "users",
)

ADDED = (
    ("ix_comments_post_org_created_id", "comments", "post_id organization_id created_at id"),
    ("ix_post_events_post_org_created_id", "post_events", "post_id organization_id created_at id"),
    ("ix_updates_feature_org_created_id", "updates", "feature_id organization_id created_at id"),
    ("ix_updates_connection", "updates", "connection_id"),
    ("ix_posts_feature", "posts", "feature_id"),
    ("ix_oauth_codes_connection", "oauth_codes", "connection_id"),
    ("ix_oauth_tokens_connection", "oauth_tokens", "connection_id"),
    ("ix_memberships_org_created_user", "memberships", "organization_id created_at user_id"),
    ("ix_memberships_team", "memberships", "team_id"),
    ("ix_invites_team", "invites", "team_id"),
)

REPLACED = (
    ("ix_comments_org_post_created_id", "comments"),
    ("ix_post_events_org_post", "post_events"),
    ("ix_updates_org_feature_created_id", "updates"),
    ("ix_oauth_codes_org_connection", "oauth_codes"),
    ("ix_oauth_tokens_org_connection", "oauth_tokens"),
    ("ix_memberships_org_created_id", "memberships"),
)


def upgrade() -> None:
    for table in TABLES:
        op.alter_column(table, "id", server_default=sa.func.uuidv7())
    for name, table, columns in ADDED:
        op.create_index(name, table, columns.split())
    for name, table in REPLACED:
        op.drop_index(name, table_name=table)
