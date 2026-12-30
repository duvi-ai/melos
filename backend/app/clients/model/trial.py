import time
from collections.abc import AsyncGenerator, Awaitable, Callable

from pydantic import BaseModel, Field, ValidationError

from app.clients import model
from app.clients.model.types import FromPerson, Purpose, Reply, Rules, Tool, Usage
from app.jobs.errors import Blocked, Outside, TryLater

POOR_WITH_TOOLS = "The model didn't use its tool the right way. Choose one that is good with tools"
RULES = Rules("You help someone find out whether a connection to you works. Be brief.")


class Color(BaseModel):
    color: str = Field(description="A color, in one word")


NOTE_COLOR = Tool(name="note_color", description="Write down a color.", input=Color)


def _describe(usage: Usage) -> str:
    if usage.input_tokens is None:
        return "The provider doesn't say how many tokens it used"
    return f"{usage.input_tokens} tokens in, {usage.output_tokens} out"


async def _write() -> str:
    started = time.monotonic()
    pieces: list[float] = []
    reply: Reply | None = None
    asked = FromPerson("Describe the sea in about 60 words.")
    async for part in model.stream(Purpose.CHAT, [RULES, asked], []):
        if isinstance(part, Reply):
            reply = part
        else:
            pieces.append(time.monotonic() - started)
    usage = reply.usage if reply else Usage()
    return f"{len(pieces)} pieces, the first after {pieces[0]:.1f} s. {_describe(usage)}"


async def _use_tool() -> str:
    asked = FromPerson("Write down the color blue with your tool.")
    reply: Reply | None = None
    async for part in model.stream(Purpose.CHAT, [RULES, asked], [NOTE_COLOR]):
        reply = part if isinstance(part, Reply) else None
    if reply is None or not reply.message.tool_calls:
        raise Blocked(POOR_WITH_TOOLS)
    try:
        Color.model_validate(reply.message.tool_calls[0].arguments)
    except ValidationError as error:
        raise Blocked(POOR_WITH_TOOLS) from error
    return _describe(reply.usage)


async def _fill_form() -> str:
    asked = FromPerson("Name the color of a clear sky at noon.")
    return _describe((await model.answer(Purpose.READ, [RULES, asked], Color)).usage)


async def _read_size() -> str:
    return f"It reads {await model.read_window()} tokens at once"


TRIALS: list[tuple[str, Callable[[], Awaitable[str]]]] = [
    ("Writing", _write),
    ("Using a tool", _use_tool),
    ("Filling in a form", _fill_form),
    ("Reading a long chat", _read_size),
]


async def _try(attempt: Callable[[], Awaitable[str]]) -> tuple[bool, str]:
    try:
        return True, f"works. {await attempt()}"
    except TryLater:
        return False, "The provider says it is asked too often. Try again later"
    except (Blocked, Outside, model.Unusable) as error:
        return False, str(error)
    except Exception as error:
        return False, f"{type(error).__name__}: {error}"


async def run() -> AsyncGenerator[tuple[bool, str]]:
    for name, attempt in TRIALS:
        works, said = await _try(attempt)
        yield works, f"{name:<20} {said}."
        if not works and attempt is _write:
            return
