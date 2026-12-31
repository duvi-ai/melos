from collections.abc import Sequence
from datetime import UTC, date, datetime
from typing import Any
from uuid import UUID

from app.chat.models import ActionKind, AgentAction
from app.chat.repository import actions as actions_repo
from app.chat.service import changes
from app.database import AsyncSession
from app.errors import AppError
from app.events import service as events
from app.posts.service import planning, posts, versions


async def get_last(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    kind: ActionKind,
    target_id: UUID,
) -> AgentAction | None:
    return await actions_repo.get_last_action(
        session, organization_id, user_id, kind=kind, target_id=target_id
    )


async def list_changes(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    post_id: UUID,
    numbers: Sequence[int],
) -> dict[int, AgentAction]:
    return await actions_repo.list_changes(session, organization_id, user_id, post_id, numbers)


async def finish(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    action_id: UUID,
    after: dict[str, Any] | None,
) -> None:
    await actions_repo.update_action(session, organization_id, user_id, action_id, after=after)
    events.tell_person(session, organization_id, user_id, "message", action_id)


async def _put_text_back(session: AsyncSession, action: AgentAction) -> None:
    organization_id, user_id = action.organization_id, action.user_id
    before = (action.before or {}).get("version_id")
    after = (action.after or {}).get("version_id")
    if before is None or after is None:
        raise AppError("CANNOT_UNDO", "There is nothing to go back to", 409)
    post = await posts.lock_own(session, organization_id, user_id, action.target_id)
    if post.state == "posted" or not await versions.has_text_of(session, post, UUID(after)):
        raise AppError("CANNOT_UNDO", "The post changed since, so undoing would lose that", 409)
    await versions.restore(session, organization_id, user_id, post.id, UUID(before))


async def _move_back(session: AsyncSession, action: AgentAction) -> None:
    before, after = action.before or {}, action.after or {}
    await planning.undo_move(
        session,
        action.organization_id,
        action.user_id,
        action.target_id,
        moved_to=date.fromisoformat(after["day"]),
        day=date.fromisoformat(before["day"]) if before["day"] else None,
        reason=before["reason"],
    )


async def undo(
    session: AsyncSession, organization_id: UUID, user_id: UUID, action_id: UUID
) -> AgentAction:
    action = await actions_repo.get_action(session, organization_id, user_id, action_id)
    if action is None:
        raise AppError("ACTION_NOT_FOUND", "Action not found", 404)
    if action.undone_at is not None:
        raise AppError("ALREADY_UNDONE", "This is already undone", 409)
    match action.kind:
        case "post_planned":
            await planning.undo_plan(session, organization_id, user_id, action.target_id)
        case "post_moved":
            await _move_back(session, action)
        case "changed":
            await changes.put_back(session, action)
        case _:
            await _put_text_back(session, action)
    await actions_repo.update_action(
        session, organization_id, user_id, action_id, undone_at=datetime.now(UTC)
    )
    events.tell_person(session, organization_id, user_id, "message", action_id)
    undone = await actions_repo.get_action(session, organization_id, user_id, action_id)
    return undone or action
