from alembic import op

revision: str = "0011"
down_revision: str | None = "0010"

PARENTS = ("teams", "connections", "features", "posts", "post_versions", "updates", "comments")

LINKS = (
    ("memberships", "team_id", "teams", "SET NULL"),
    ("invites", "team_id", "teams", "SET NULL"),
    ("updates", "connection_id", "connections", "SET NULL"),
    ("updates", "feature_id", "features", "RESTRICT"),
    ("oauth_codes", "connection_id", "connections", "CASCADE"),
    ("oauth_tokens", "connection_id", "connections", "CASCADE"),
    ("posts", "feature_id", "features", "SET NULL"),
    ("posts", "version_id", "post_versions", "SET NULL"),
    ("post_versions", "post_id", "posts", "CASCADE"),
    ("post_events", "post_id", "posts", "CASCADE"),
    ("post_updates", "post_id", "posts", "CASCADE"),
    ("post_updates", "update_id", "updates", "CASCADE"),
    ("comments", "post_id", "posts", "CASCADE"),
    ("comments", "parent_id", "comments", "CASCADE"),
    ("comment_reactions", "comment_id", "comments", "CASCADE"),
)


def upgrade() -> None:
    for parent in PARENTS:
        op.create_unique_constraint(f"uq_{parent}_org_id", parent, ["organization_id", "id"])
    for table, column, parent, ondelete in LINKS:
        name = f"fk_{table}_{column.removesuffix('_id')}"
        op.drop_constraint(
            name if parent == "post_versions" else f"{table}_{column}_fkey",
            table,
            type_="foreignkey",
        )
        op.create_foreign_key(
            name,
            table,
            parent,
            ["organization_id", column],
            ["organization_id", "id"],
            ondelete=f"SET NULL ({column})" if ondelete == "SET NULL" else ondelete,
        )
