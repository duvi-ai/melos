import json
import logging
from typing import Any
from uuid import UUID

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.config import get_settings

logger = logging.getLogger(__name__)

PENDING_KEY = "melos_pending_signals"
READY_KEY = "melos_ready_signals"

_redis_client: Redis | None = None


def organization_channel(organization_id: UUID) -> str:
    return f"org:{organization_id}"


def person_channel(organization_id: UUID, user_id: UUID) -> str:
    return f"person:{organization_id}:{user_id}"


def _queue(session: Any, channel: str, kind: str, entity_id: UUID | str) -> None:
    pending = session.info.setdefault(PENDING_KEY, [])
    pending.append((channel, kind, str(entity_id)))


def tell_organization(
    session: Any,
    organization_id: UUID,
    kind: str,
    entity_id: UUID | str,
) -> None:
    _queue(session, organization_channel(organization_id), kind, entity_id)


def tell_person(
    session: Any,
    organization_id: UUID,
    user_id: UUID,
    kind: str,
    entity_id: UUID | str,
) -> None:
    _queue(session, person_channel(organization_id, user_id), kind, entity_id)


def mark_signals_ready(sync_session: Any) -> None:
    pending = sync_session.info.pop(PENDING_KEY, None)
    if not pending:
        return
    ready = sync_session.info.setdefault(READY_KEY, [])
    ready.extend(pending)


def clear_pending_signals(sync_session: Any) -> None:
    sync_session.info.pop(PENDING_KEY, None)


def get_redis() -> Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = Redis.from_url(
            get_settings().redis_url,
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
    return _redis_client


def new_subscriber_client() -> Redis:
    return Redis.from_url(
        get_settings().redis_url,
        decode_responses=True,
        socket_connect_timeout=2,
    )


async def close_redis() -> None:
    global _redis_client
    if _redis_client is not None:
        await _redis_client.aclose()
        _redis_client = None


async def flush_signals(session: Any) -> None:
    ready = session.info.pop(READY_KEY, None)
    if not ready:
        return
    client = get_redis()
    for channel, kind, entity_id in ready:
        message = json.dumps({"kind": kind, "id": entity_id})
        try:
            await client.publish(channel, message)
        except (RedisError, OSError) as exc:
            logger.warning("event publish failed channel=%s kind=%s error=%s", channel, kind, exc)
