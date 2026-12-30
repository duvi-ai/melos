import logging
from collections.abc import AsyncGenerator
from time import monotonic
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi.sse import EventSourceResponse, ServerSentEvent
from redis.asyncio.client import PubSub
from redis.exceptions import RedisError

from app.auth import service as auth
from app.auth.dependencies import CurrentToken
from app.database import transaction
from app.errors import AppError
from app.events import service as events
from app.organizations import service as orgs

logger = logging.getLogger(__name__)

router = APIRouter(tags=["events"])

CHECK_AGAIN_SECONDS = 60


async def _check_access(organization_id: UUID, token: str) -> UUID:
    user = await auth.authenticate(token)
    async with transaction() as session:
        await orgs.get_member(session, organization_id, user.id)
    return user.id


async def _still_allowed(organization_id: UUID, token: str) -> bool:
    try:
        await _check_access(organization_id, token)
    except AppError:
        return False
    return True


async def _listen(organization_id: UUID, token: CurrentToken) -> AsyncGenerator[PubSub]:
    user_id = await _check_access(organization_id, token)
    async with events.listen(organization_id, user_id) as signals:
        yield signals


@router.get("/organizations/{organization_id}/events", response_class=EventSourceResponse)
async def stream_events(
    organization_id: UUID,
    token: CurrentToken,
    signals: Annotated[PubSub, Depends(_listen)],
) -> AsyncGenerator[ServerSentEvent]:
    yield ServerSentEvent(comment="connected")
    check_at = monotonic() + CHECK_AGAIN_SECONDS
    while True:
        try:
            signal = await events.next_signal(signals, check_at - monotonic())
        except RedisError as error:
            logger.warning("stream ended organization=%s error=%s", organization_id, error)
            return
        if signal is not None:
            yield ServerSentEvent(event=signal.kind, data={"id": signal.id})
        if monotonic() >= check_at:
            if not await _still_allowed(organization_id, token):
                return
            check_at = monotonic() + CHECK_AGAIN_SECONDS
