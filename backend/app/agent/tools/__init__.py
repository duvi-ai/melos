import asyncio
import hashlib
import logging
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass, field, replace
from typing import Any, Protocol
from uuid import UUID

from pydantic import BaseModel, ValidationError

from app.agent.page.texts import mark_material
from app.chat.schemas import Source
from app.clients.model import Message, Tool, ToolCall
from app.errors import AppError

logger = logging.getLogger(__name__)

TOOL_SECONDS = 30
CUT = "\n[Cut here because it is long. Ask for something narrower to see the rest.]"
TOO_SLOW = "This took too long. Go on without it, or ask for something narrower."
WOKEN = "wake:"
BROKEN = "This didn't work. Go on without it, and say so if it matters."


@dataclass(frozen=True)
class Work:
    organization_id: UUID
    user_id: UUID
    job_id: UUID
    is_woken: bool = False

    @property
    def run(self) -> str:
        return f"{WOKEN if self.is_woken else ''}{self.job_id}:"

    def get_key(self, tool: str, given: BaseModel) -> str:
        said = hashlib.sha256(f"{tool} {given.model_dump_json()}".encode()).hexdigest()
        return f"{self.run}{said}"


@dataclass(frozen=True)
class Result:
    text: str
    sources: list[Source] = field(default_factory=list)
    suggestions: str = ""


@dataclass(frozen=True)
class AgentTool[Input: BaseModel]:
    name: str
    description: str
    input: type[Input]
    describe: Callable[[Input], str]
    run: Callable[[Work, Input], Awaitable[str | Result]]
    is_material: bool = False
    seconds: int = TOOL_SECONDS
    refuse: Callable[[Input, Sequence[Message]], str | None] | None = None

    @property
    def offer(self) -> Tool:
        return Tool(self.name, self.description, self.input)


class Audience(Protocol):
    async def do(self, doing: str) -> None: ...

    async def think(self, text: str) -> None: ...

    async def add(self, text: str) -> None: ...

    async def send_rest(self) -> None: ...


class Unheard:
    async def do(self, doing: str) -> None: ...

    async def think(self, text: str) -> None: ...

    async def add(self, text: str) -> None: ...

    async def send_rest(self) -> None: ...


def list_changes(labels: dict[str, str], given: dict[str, Any]) -> str:
    def write(value: Any) -> str:
        match value:
            case bool():
                return "yes" if value else "no"
            case list():
                return ", ".join(value) or "none"
            case _:
                return str(value) or "empty"

    return "\n".join(f"{labels[name]}: {write(value)}" for name, value in given.items())


def _cut(text: str, most_bytes: int) -> str:
    if len(text.encode()) <= most_bytes:
        return text
    kept = text.encode()[:most_bytes].decode(errors="ignore")
    whole_lines = kept.rpartition("\n")[0]
    return (whole_lines or kept) + CUT


def _explain(error: ValidationError) -> str:
    problems = "; ".join(
        f"{'.'.join(str(part) for part in found['loc']) or 'input'}: {found['msg']}"
        for found in error.errors()
    )
    return f"The input doesn't fit. {problems}. Correct it and call the tool again."


async def use(
    tools: list[AgentTool[Any]],
    work: Work,
    call: ToolCall,
    audience: Audience,
    sent: Sequence[Message],
    *,
    most_bytes: int,
) -> Result:
    tool = next((tool for tool in tools if tool.name == call.name), None)
    if tool is None:
        known = ", ".join(tool.name for tool in tools)
        return Result(f"There is no tool called {call.name}. You have: {known}.")
    if call.problem is not None:
        return Result(f"The input can't be read: {call.problem}. Send it again as valid JSON.")
    try:
        given = tool.input.model_validate(call.arguments)
        if tool.refuse and (refused := tool.refuse(given, sent)):
            return Result(refused)
        await audience.do(tool.describe(given))
        async with asyncio.timeout(tool.seconds):
            ran = await tool.run(work, given)
        result = ran if isinstance(ran, Result) else Result(ran)
        said = _cut(result.text, most_bytes)
    except ValidationError as error:
        return Result(_explain(error))
    except AppError as error:
        return Result(error.message)
    except TimeoutError:
        return Result(TOO_SLOW)
    except Exception:
        logger.exception("tool failed tool=%s job_id=%s", tool.name, work.job_id)
        return Result(BROKEN)
    return replace(result, text=mark_material(tool.name, said) if tool.is_material else said)
