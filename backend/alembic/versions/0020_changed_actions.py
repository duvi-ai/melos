from alembic import op

revision: str = "0020"
down_revision: str | None = "0019"


def upgrade() -> None:
    op.drop_constraint("ck_agent_actions_kind", "agent_actions", type_="check")
    op.create_check_constraint(
        "ck_agent_actions_kind",
        "agent_actions",
        "kind IN ('note_added', 'note_changed', 'note_forgotten', 'post_written', "
        "'post_changed', 'post_planned', 'post_moved', 'launch_added', 'changed')",
    )
