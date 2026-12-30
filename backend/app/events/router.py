import asyncio
import contextlib
import json
import logging
import time
from collections.abc import AsyncGenerator
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from fastapi.sse import EventSourceResponse, ServerSentEvent
from redis.exceptions import RedisError

from app.auth import service as auth
from app.auth.dependencies import CurrentToken
from app.database import transaction
from app.errors import AppError
from app.events import service as events
from app.organizations import service as orgs

logger = logging.getLogger(__name__)

router = APIRouter(tags=["events"])

RECHECK_INTERVAL_SECONDS = 60.0
POLL_TIMEOUT_SECONDS = 1.0
MAX_RECONNECT_WAIT_SECONDS = 5.0


async def _verify_access(organization_id: UUID, token: str) -> UUID:
    async with transaction() as session:
        user = await auth.authenticate(session, token)
        await orgs.get_member(session, organization_id, user.id)
        return user.id


async def _verified_user_id(organization_id: UUID, token: CurrentToken) -> UUID:
    return await _verify_access(organization_id, token)


VerifiedUserId = Annotated[UUID, Depends(_verified_user_id)]


async def _recheck_if_due(
    organization_id: UUID,
    token: str,
    next_check: float,
) -> tuple[bool, float]:
    if time.monotonic() < next_check:
        return True, next_check
    try:
        await _verify_access(organization_id, token)
    except AppError:
        return False, next_check
    return True, time.monotonic() + RECHECK_INTERVAL_SECONDS


@router.get("/organizations/{organization_id}/events", response_class=EventSourceResponse)
async def stream_events(
    organization_id: UUID,
    user_id: VerifiedUserId,
    token: CurrentToken,
    request: Request,
) -> AsyncGenerator[ServerSentEvent]:
    channels = (
        events.organization_channel(organization_id),
        events.person_channel(organization_id, user_id),
    )
    next_check = time.monotonic() + RECHECK_INTERVAL_SECONDS
    retry_wait = 0.5

    while not await request.is_disconnected():
        allowed, next_check = await _recheck_if_due(organization_id, token, next_check)
        if not allowed:
            return
        client = events.new_subscriber_client()
        pubsub = client.pubsub()
        try:
            await pubsub.subscribe(*channels)
            retry_wait = 0.5
            while not await request.is_disconnected():
                allowed, next_check = await _recheck_if_due(organization_id, token, next_check)
                if not allowed:
                    return
                message = await pubsub.get_message(
                    ignore_subscribe_messages=True,
                    timeout=POLL_TIMEOUT_SECONDS,
                )
                if message is None:
                    continue
                raw = message.get("data")
                if not isinstance(raw, str):
                    continue
                try:
                    parsed = json.loads(raw)
                except ValueError:
                    continue
                kind = parsed.get("kind")
                entity_id = parsed.get("id")
                if isinstance(kind, str) and isinstance(entity_id, str):
                    yield ServerSentEvent(event=kind, data={"id": entity_id})
        except (RedisError, OSError) as exc:
            logger.warning("event stream redis error org=%s error=%s", organization_id, exc)
            await asyncio.sleep(retry_wait)
            retry_wait = min(retry_wait * 2, MAX_RECONNECT_WAIT_SECONDS)
        except asyncio.CancelledError:
            raise
        finally:
            with contextlib.suppress(RedisError, OSError):
                await pubsub.aclose()
            with contextlib.suppress(RedisError, OSError):
                await client.aclose()
