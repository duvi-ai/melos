import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from functools import partial
from uuid import UUID

from pydantic import BaseModel, JsonValue

from app.clients import redis
from app.clients.redis import Messages
from app.database import AsyncSession, after_commit
from app.errors import AppError
from app.jobs.errors import Outside

logger = logging.getLogger(__name__)


class Signal(BaseModel):
    kind: str
    id: UUID
    content: dict[str, JsonValue] = {}


def _organization_channel(organization_id: UUID) -> str:
    return f"organization:{organization_id}"


def _person_channel(organization_id: UUID, user_id: UUID) -> str:
    return f"organization:{organization_id}:person:{user_id}"


async def _send(channel: str, signal: Signal) -> None:
    try:
        await redis.publish(channel, signal.model_dump_json())
    except Outside as error:
        logger.warning("signal lost kind=%s error=%s", signal.kind, error)


def _tell(session: AsyncSession, channel: str, kind: str, id: UUID) -> None:
    after_commit(session, partial(_send, channel, Signal(kind=kind, id=id)))


def tell_organization(session: AsyncSession, organization_id: UUID, kind: str, id: UUID) -> None:
    _tell(session, _organization_channel(organization_id), kind, id)


def tell_person(
    session: AsyncSession, organization_id: UUID, user_id: UUID, kind: str, id: UUID
) -> None:
    _tell(session, _person_channel(organization_id, user_id), kind, id)


async def send_to_person(
    organization_id: UUID, user_id: UUID, kind: str, id: UUID, content: dict[str, JsonValue]
) -> None:
    signal = Signal(kind=kind, id=id, content=content)
    await _send(_person_channel(organization_id, user_id), signal)


@asynccontextmanager
async def listen(organization_id: UUID, user_id: UUID) -> AsyncGenerator[Messages]:
    channels = _organization_channel(organization_id), _person_channel(organization_id, user_id)
    try:
        async with redis.subscribe(*channels) as messages:
            yield messages
    except Outside as error:
        raise AppError("NOT_READY", "Live updates aren't available right now", 503) from error


async def next_signal(messages: Messages, wait_seconds: float) -> Signal | None:
    message = await messages.next(wait_seconds)
    return Signal.model_validate_json(message) if message else None
