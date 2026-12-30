from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from redis.asyncio import Redis
from redis.asyncio.client import PubSub
from redis.asyncio.retry import Retry
from redis.backoff import NoBackoff
from redis.exceptions import RedisError

from app.config import get_settings
from app.jobs.errors import Outside

ANSWER_SECONDS = 2
MOST_LISTENERS = 5000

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
    max_connections=MOST_LISTENERS,
)


class Messages:
    def __init__(self, pubsub: PubSub) -> None:
        self._pubsub = pubsub

    async def next(self, wait_seconds: float) -> bytes | None:
        try:
            message = await self._pubsub.get_message(timeout=max(wait_seconds, 0))
        except RedisError as error:
            raise Outside(f"Redis error: {type(error).__name__}") from error
        return message["data"] if message else None


async def publish(channel: str, message: str) -> None:
    try:
        await _sender.publish(channel, message)
    except RedisError as error:
        raise Outside(f"Redis error: {type(error).__name__}") from error


async def keep(key: str, value: str, *, seconds: int) -> None:
    try:
        await _sender.set(key, value, ex=seconds)
    except RedisError as error:
        raise Outside(f"Redis error: {type(error).__name__}") from error


async def read(key: str) -> str | bytes | None:
    try:
        return await _sender.get(key)
    except RedisError as error:
        raise Outside(f"Redis error: {type(error).__name__}") from error


async def forget(key: str) -> None:
    try:
        await _sender.delete(key)
    except RedisError as error:
        raise Outside(f"Redis error: {type(error).__name__}") from error


@asynccontextmanager
async def subscribe(*channels: str) -> AsyncGenerator[Messages]:
    async with _listener.pubsub(ignore_subscribe_messages=True) as pubsub:
        try:
            await pubsub.subscribe(*channels)
            await pubsub.get_message(timeout=ANSWER_SECONDS)
        except RedisError as error:
            raise Outside(f"Redis error: {type(error).__name__}") from error
        yield Messages(pubsub)


async def close() -> None:
    await _sender.aclose()
    await _listener.aclose()
