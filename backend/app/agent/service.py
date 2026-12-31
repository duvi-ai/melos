import time
from asyncio import CancelledError
from collections.abc import AsyncGenerator
from contextlib import aclosing, asynccontextmanager
from dataclasses import asdict, dataclass, field
from datetime import timedelta
from uuid import UUID

from pydantic import BaseModel

from app.agent import repository as agent_repo
from app.clients import model
from app.clients.model import Found, Message, Purpose, Reply, Thought, Tool, Usage
from app.config import get_settings
from app.database import AsyncSession, transaction
from app.jobs.errors import Blocked, Outside, TryLater

KEEP_CALLS = timedelta(days=365)
BLOCKED = "blocked"
FAILED = "failed"
ERRORS: dict[type[BaseException], str] = {
    Blocked: BLOCKED,
    Outside: "outside",
    TryLater: "busy",
    model.Refused: "refused",
    model.CutOff: "cut_off",
    model.Unfit: "unfit",
    CancelledError: "stopped",
    GeneratorExit: "stopped",
}


@dataclass(frozen=True)
class Caller:
    organization_id: UUID
    user_id: UUID | None


@dataclass
class _Call:
    usage: Usage = field(default_factory=Usage)
    error: str | None = None


@asynccontextmanager
async def _record(caller: Caller, purpose: Purpose) -> AsyncGenerator[_Call]:
    call = _Call()
    started = time.monotonic()
    try:
        yield call
    except BaseException as error:
        call.error = ERRORS.get(type(error), FAILED)
        if isinstance(error, model.Unusable):
            call.usage = error.usage
        raise
    finally:
        async with transaction() as session:
            await agent_repo.add_call(
                session,
                caller.organization_id,
                user_id=caller.user_id,
                purpose=purpose,
                model=get_settings().model,
                milliseconds=round((time.monotonic() - started) * 1000),
                error=call.error,
                **asdict(call.usage),
            )


async def stream(
    caller: Caller,
    purpose: Purpose,
    messages: list[Message],
    tools: list[Tool],
    *,
    may_use_tools: bool = True,
) -> AsyncGenerator[str | Thought | Reply]:
    async with (
        _record(caller, purpose) as call,
        aclosing(model.stream(purpose, messages, tools, may_use_tools=may_use_tools)) as parts,
    ):
        async for part in parts:
            if isinstance(part, Reply):
                call.usage = part.usage
            yield part


async def search(caller: Caller, messages: list[Message], *, may_search: bool) -> Found:
    async with _record(caller, Purpose.SEARCH) as call:
        found = await model.search(messages, may_search=may_search)
        call.usage = found.usage
        return found


async def answer[T: BaseModel](
    caller: Caller, purpose: Purpose, messages: list[Message], schema: type[T]
) -> T:
    async with _record(caller, purpose) as call:
        answered = await model.answer(purpose, messages, schema)
        call.usage = answered.usage
        return answered.value


async def is_blocked(session: AsyncSession, organization_id: UUID) -> bool:
    last = await agent_repo.get_last_call(session, organization_id)
    return last is not None and last.error == BLOCKED and last.model == get_settings().model


async def clean(session: AsyncSession) -> None:
    await agent_repo.delete_calls_before_everywhere(session, KEEP_CALLS)
