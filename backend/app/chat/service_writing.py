import logging
from time import monotonic
from uuid import UUID

from pydantic import BaseModel

from app.clients import redis
from app.events import service as events
from app.jobs.errors import Outside

logger = logging.getLogger(__name__)

KEEP_SECONDS = 600
SEND_EVERY_SECONDS = 0.1


class Words(BaseModel):
    message_id: UUID
    number: int = 0
    doing: str | None = None
    text: str = ""


def _get_key(organization_id: UUID, user_id: UUID) -> str:
    return f"writing:{organization_id}:{user_id}"


async def read(organization_id: UUID, user_id: UUID) -> Words | None:
    try:
        kept = await redis.read(_get_key(organization_id, user_id))
    except Outside as error:
        logger.warning("words so far not read error=%s", error)
        return None
    return Words.model_validate_json(kept) if kept else None


async def forget(organization_id: UUID, user_id: UUID) -> None:
    try:
        await redis.forget(_get_key(organization_id, user_id))
    except Outside as error:
        logger.warning("words so far not forgotten error=%s", error)


class Writing:
    def __init__(self, organization_id: UUID, user_id: UUID, message_id: UUID) -> None:
        self._organization_id = organization_id
        self._user_id = user_id
        self._words = Words(message_id=message_id)
        self._unsent = ""
        self._sent_at = 0.0
        self._is_heard = True

    async def start(self) -> None:
        before = await read(self._organization_id, self._user_id)
        self._words.number = before.number if before else 0
        await self._begin(None)

    async def do(self, doing: str) -> None:
        await self._begin(doing)

    async def add(self, text: str) -> None:
        self._unsent += text
        if monotonic() - self._sent_at >= SEND_EVERY_SECONDS:
            await self.send_rest()

    async def send_rest(self) -> None:
        if self._unsent:
            text, self._unsent = self._unsent, ""
            self._words.doing = None
            self._words.text += text
            await self._send(text, clear=False)

    async def _begin(self, doing: str | None) -> None:
        self._unsent = ""
        self._words.doing = doing
        self._words.text = ""
        await self._send("", clear=True)

    async def _send(self, text: str, *, clear: bool) -> None:
        if not self._is_heard:
            return
        self._words.number += 1
        self._sent_at = monotonic()
        try:
            await redis.keep(
                _get_key(self._organization_id, self._user_id),
                self._words.model_dump_json(),
                seconds=KEEP_SECONDS,
            )
        except Outside as error:
            logger.warning("reply is written without being shown error=%s", error)
            self._is_heard = False
            return
        await events.send_to_person(
            self._organization_id,
            self._user_id,
            "reply",
            self._words.message_id,
            {
                "number": self._words.number,
                "clear": clear,
                "doing": self._words.doing,
                "text": text,
            },
        )
