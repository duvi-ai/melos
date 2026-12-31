import sqlalchemy as sa

from alembic import op

revision: str = "0017"
down_revision: str | None = "0016"


def upgrade() -> None:
    op.add_column(
        "comments",
        sa.Column("made_by", sa.Text(), server_default="person", nullable=False),
    )
    op.add_column("comments", sa.Column("request_state", sa.Text(), nullable=True))
    op.create_check_constraint("ck_comments_made_by", "comments", "made_by IN ('person', 'melos')")
    op.create_check_constraint(
        "ck_comments_request_state",
        "comments",
        "request_state IN ('seen', 'working', 'changed', 'answered', 'question', 'failed')",
    )
