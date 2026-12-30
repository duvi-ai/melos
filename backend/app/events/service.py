import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from functools import partial
from uuid import UUID

from pydantic import BaseModel
from redis.asyncio import Redis
from redis.asyncio.client import PubSub
from redis.asyncio.retry import Retry
from redis.backoff import NoBackoff
from redis.exceptions import RedisError

from app.config import get_settings
from app.database import AsyncSession, after_commit
from app.errors import AppError

logger = logging.getLogger(__name__)

ANSWER_SECONDS = 2
MOST_OPEN_TABS = 5000

_sender = Redis.from_url(
    get_settings().redis_url,
    socket_connect_timeout=ANSWER_SECONDS,
    socket_timeout=ANSWER_SECONDS,
    retry=Retry(NoBackoff(), 1),
)
_listener = Redis.from_url(
    get_settings().redis_url,
    socket_connect_timeout=ANSWER_SECONDS,
    retry=Retry(NoBackoff(), 0),
    max_connections=MOST_OPEN_TABS,
)


class Signal(BaseModel):
    kind: str
    id: UUID


def _organization_channel(organization_id: UUID) -> str:
    return f"organization:{organization_id}"


def _person_channel(organization_id: UUID, user_id: UUID) -> str:
    return f"organization:{organization_id}:person:{user_id}"


async def _send(channel: str, signal: Signal) -> None:
    try:
        await _sender.publish(channel, signal.model_dump_json())
    except RedisError as error:
        logger.warning("signal lost kind=%s error=%s", signal.kind, error)


def _tell(session: AsyncSession, channel: str, kind: str, id: UUID) -> None:
    after_commit(session, partial(_send, channel, Signal(kind=kind, id=id)))


def tell_organization(session: AsyncSession, organization_id: UUID, kind: str, id: UUID) -> None:
    _tell(session, _organization_channel(organization_id), kind, id)


def tell_person(
    session: AsyncSession, organization_id: UUID, user_id: UUID, kind: str, id: UUID
) -> None:
    _tell(session, _person_channel(organization_id, user_id), kind, id)


@asynccontextmanager
async def listen(organization_id: UUID, user_id: UUID) -> AsyncGenerator[PubSub]:
    async with _listener.pubsub(ignore_subscribe_messages=True) as signals:
        try:
            await signals.subscribe(
                _organization_channel(organization_id),
                _person_channel(organization_id, user_id),
            )
            await signals.get_message(timeout=ANSWER_SECONDS)
        except RedisError as error:
            raise AppError("NOT_READY", "Live updates aren't available right now", 503) from error
        yield signals


async def next_signal(signals: PubSub, wait_seconds: float) -> Signal | None:
    message = await signals.get_message(timeout=max(wait_seconds, 0))
    return Signal.model_validate_json(message["data"]) if message else None


async def close() -> None:
    await _sender.aclose()
    await _listener.aclose()
