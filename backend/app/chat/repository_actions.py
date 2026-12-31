from collections.abc import Sequence
from typing import Any
from uuid import UUID

from sqlalchemy import Text, cast, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.chat.models import ActionKind, AgentAction
from app.posts.models import PostVersion


async def add_action(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    key: str,
    kind: ActionKind,
    target_id: UUID,
    before: dict[str, Any] | None,
    after: dict[str, Any] | None,
) -> bool:
    added = await session.scalar(
        insert(AgentAction)
        .values(
            organization_id=organization_id,
            user_id=user_id,
            key=key,
            kind=kind,
            target_id=target_id,
            before=before,
            after=after,
        )
        .on_conflict_do_nothing(index_elements=["key"])
        .returning(AgentAction.id)
    )
    return added is not None


async def get_action(
    session: AsyncSession, organization_id: UUID, user_id: UUID, action_id: UUID
) -> AgentAction | None:
    return await session.scalar(
        select(AgentAction)
        .where(
            AgentAction.organization_id == organization_id,
            AgentAction.user_id == user_id,
            AgentAction.id == action_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )


async def get_last_action(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    kind: ActionKind,
    target_id: UUID,
) -> AgentAction | None:
    return await session.scalar(
        select(AgentAction)
        .where(
            AgentAction.organization_id == organization_id,
            AgentAction.user_id == user_id,
            AgentAction.kind == kind,
            AgentAction.target_id == target_id,
        )
        .order_by(AgentAction.id.desc())
        .limit(1)
    )


async def list_changes(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    post_id: UUID,
    numbers: Sequence[int],
) -> dict[int, AgentAction]:
    result = await session.execute(
        select(PostVersion.number, AgentAction)
        .join(PostVersion, cast(PostVersion.id, Text) == AgentAction.after["version_id"].astext)
        .where(
            AgentAction.organization_id == organization_id,
            AgentAction.user_id == user_id,
            AgentAction.kind == "post_changed",
            AgentAction.target_id == post_id,
            PostVersion.organization_id == organization_id,
            PostVersion.post_id == post_id,
            PostVersion.number.in_(numbers),
        )
    )
    return {number: action for number, action in result.all()}


async def update_action(
    session: AsyncSession, organization_id: UUID, user_id: UUID, action_id: UUID, **values: Any
) -> None:
    await session.execute(
        update(AgentAction)
        .where(
            AgentAction.organization_id == organization_id,
            AgentAction.user_id == user_id,
            AgentAction.id == action_id,
        )
        .values(**values)
    )


async def list_actions_of_run(
    session: AsyncSession, organization_id: UUID, user_id: UUID, run: str
) -> list[AgentAction]:
    result = await session.scalars(
        select(AgentAction)
        .where(
            AgentAction.organization_id == organization_id,
            AgentAction.user_id == user_id,
            AgentAction.message_id.is_(None),
            AgentAction.key.startswith(run, autoescape=True),
        )
        .order_by(AgentAction.id)
    )
    return list(result)


async def link_actions(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    action_ids: Sequence[UUID],
    message_id: UUID,
) -> None:
    await session.execute(
        update(AgentAction)
        .where(
            AgentAction.organization_id == organization_id,
            AgentAction.user_id == user_id,
            AgentAction.id.in_(action_ids),
        )
        .values(message_id=message_id, updated_at=func.now())
    )


async def list_actions(
    session: AsyncSession, organization_id: UUID, user_id: UUID, message_ids: Sequence[UUID]
) -> list[AgentAction]:
    result = await session.scalars(
        select(AgentAction)
        .where(
            AgentAction.organization_id == organization_id,
            AgentAction.user_id == user_id,
            AgentAction.message_id.in_(message_ids),
        )
        .order_by(AgentAction.id)
    )
    return list(result)
