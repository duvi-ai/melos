import asyncio
import hashlib
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any, Protocol
from uuid import UUID

from pydantic import BaseModel, ValidationError

from app.agent.texts import mark_material
from app.clients.model import Tool, ToolCall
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
class AgentTool[Input: BaseModel]:
    name: str
    description: str
    input: type[Input]
    describe: Callable[[Input], str]
    run: Callable[[Work, Input], Awaitable[str]]
    is_material: bool = False

    @property
    def offer(self) -> Tool:
        return Tool(self.name, self.description, self.input)


class Audience(Protocol):
    async def do(self, doing: str) -> None: ...

    async def add(self, text: str) -> None: ...

    async def send_rest(self) -> None: ...


class Unheard:
    async def do(self, doing: str) -> None: ...

    async def add(self, text: str) -> None: ...

    async def send_rest(self) -> None: ...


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
    *,
    most_bytes: int,
) -> str:
    tool = next((tool for tool in tools if tool.name == call.name), None)
    if tool is None:
        known = ", ".join(tool.name for tool in tools)
        return f"There is no tool called {call.name}. You have: {known}."
    if call.problem is not None:
        return f"The input can't be read: {call.problem}. Send it again as valid JSON."
    try:
        given = tool.input.model_validate(call.arguments)
        await audience.do(tool.describe(given))
        async with asyncio.timeout(TOOL_SECONDS):
            said = _cut(await tool.run(work, given), most_bytes)
    except ValidationError as error:
        return _explain(error)
    except AppError as error:
        return error.message
    except TimeoutError:
        return TOO_SLOW
    except Exception:
        logger.exception("tool failed tool=%s job_id=%s", tool.name, work.job_id)
        return BROKEN
    return mark_material(tool.name, said) if tool.is_material else said
