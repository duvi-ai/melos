import logging
from time import monotonic
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

from app.chat.schemas import Thinking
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
    thinking: list[Thinking] = []
    seconds: int = 0

    def think(self, kind: Literal["thought", "step"], text: str) -> None:
        if kind == "thought" and self.thinking and self.thinking[-1].kind == kind:
            self.thinking[-1].text += text
        else:
            self.thinking.append(Thinking(kind=kind, text=text))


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
        self._unsent_thought = ""
        self._started_at = monotonic()
        self._sent_at = 0.0
        self._is_heard = True

    async def start(self) -> None:
        before = await read(self._organization_id, self._user_id)
        self._words.number = before.number if before else 0
        await self._begin(None)

    async def do(self, doing: str) -> None:
        await self._begin(doing)

    async def think(self, text: str) -> None:
        self._unsent_thought += text
        await self._send_soon()

    async def add(self, text: str) -> None:
        self._unsent += text
        await self._send_soon()

    async def send_rest(self) -> None:
        if self._unsent or self._unsent_thought:
            await self._send_unsent(clear=False)

    async def _send_soon(self) -> None:
        if monotonic() - self._sent_at >= SEND_EVERY_SECONDS:
            await self.send_rest()

    async def _begin(self, doing: str | None) -> None:
        self._unsent = ""
        self._words.doing = doing
        self._words.text = ""
        await self._send_unsent(clear=True)

    async def _send_unsent(self, *, clear: bool) -> None:
        text, self._unsent = self._unsent, ""
        thought, self._unsent_thought = self._unsent_thought, ""
        words = self._words
        if thought:
            words.think("thought", thought)
        if clear and words.doing:
            words.think("step", words.doing)
        if text:
            if not words.text:
                words.seconds = round(monotonic() - self._started_at)
            words.doing = None
            words.text += text
        await self._send(text, thought, clear=clear)

    async def _send(self, text: str, thought: str, *, clear: bool) -> None:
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
                "thought": thought,
                "seconds": self._words.seconds,
            },
        )
