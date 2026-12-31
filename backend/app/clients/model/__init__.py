import asyncio
from collections.abc import AsyncGenerator, Generator
from contextlib import aclosing, contextmanager
from dataclasses import replace
from types import ModuleType
from typing import Any

from langchain_core.exceptions import ModelRefusalError
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage
from pydantic import BaseModel

from app.clients.model import anthropic, calls, google, ollama, openai, openrouter, vertex
from app.clients.model.calls import estimate_tokens
from app.clients.model.errors import (
    TOO_SLOW,
    CutOff,
    Refused,
    Unfit,
    Unusable,
    read_known,
)
from app.clients.model.types import (
    LIMITS,
    Answer,
    Found,
    FromModel,
    FromPerson,
    FromTool,
    Message,
    Purpose,
    Reply,
    Rules,
    Source,
    Thought,
    Tool,
    ToolCall,
    Usage,
)
from app.config import LEAST_CONTEXT_TOKENS, get_settings
from app.jobs.errors import Blocked, Outside

__all__ = [
    "Answer",
    "CutOff",
    "Found",
    "FromModel",
    "FromPerson",
    "FromTool",
    "Message",
    "Purpose",
    "Refused",
    "Reply",
    "Rules",
    "Source",
    "Thought",
    "Tool",
    "ToolCall",
    "Unfit",
    "Unusable",
    "Usage",
    "answer",
    "can_read_web",
    "estimate_tokens",
    "read_room",
    "read_window",
    "search",
    "stream",
]

UNKNOWN_WINDOW_TOKENS = 128_000

PROVIDERS: dict[str, ModuleType] = {
    "anthropic": anthropic,
    "openai": openai,
    "google": google,
    "vertex": vertex,
    "openrouter": openrouter,
    "ollama": ollama,
}


def _pick() -> tuple[ModuleType, str]:
    provider, _, name = get_settings().model.partition(":")
    if not provider:
        raise Blocked("MODEL isn't set")
    return PROVIDERS[provider], name


@contextmanager
def _explain(provider: ModuleType) -> Generator[None]:
    try:
        yield
    except (Blocked, Outside, Unusable):
        raise
    except TimeoutError as error:
        raise Outside(TOO_SLOW) from error
    except ModelRefusalError as error:
        raise Refused("The model refused to answer", Usage()) from error
    except Exception as error:
        known = provider.read_error(error) or read_known(error)
        if known is None:
            raise
        raise known from error


def _read_cache_mark(provider: ModuleType) -> dict[str, Any] | None:
    if provider is anthropic:
        return anthropic.CACHE_MARK
    if provider is openai and not get_settings().model_base_url:
        return openai.CACHE_MARK
    return None


async def _prepare(
    provider: ModuleType,
    name: str,
    purpose: Purpose,
    messages: list[Message],
    schemas: list[type[BaseModel]],
) -> tuple[BaseChatModel, list[BaseMessage]]:
    cache_mark = _read_cache_mark(provider)
    ready = [calls.to_langchain(message, cache_mark) for message in messages]
    if provider is ollama:
        await ollama.check_size(name, purpose, calls.estimate_tokens(messages, schemas))
    return await asyncio.to_thread(provider.connect, name, purpose), ready


async def read_window() -> int:
    provider, name = _pick()
    with _explain(provider):
        if provider is ollama:
            window = await ollama.read_window(name)
        else:
            connected = await asyncio.to_thread(provider.connect, name, Purpose.CHAT)
            known = connected.profile or {}
            window = (
                get_settings().model_context_tokens
                or known.get("max_input_tokens")
                or UNKNOWN_WINDOW_TOKENS
            )
    if window < LEAST_CONTEXT_TOKENS:
        raise Blocked(
            f"The model in MODEL can only read {window} tokens. "
            f"Choose one with {LEAST_CONTEXT_TOKENS} or more"
        )
    return window


async def read_room(purpose: Purpose) -> int:
    return await read_window() - LIMITS[purpose].output_tokens


async def stream(
    purpose: Purpose, messages: list[Message], tools: list[Tool], *, may_use_tools: bool = True
) -> AsyncGenerator[str | Thought | Reply]:
    provider, name = _pick()
    with _explain(provider):
        connected, ready = await _prepare(
            provider, name, purpose, messages, [tool.input for tool in tools]
        )
        never = anthropic.NO_TOOL_NOW if provider is anthropic else "none"
        parts = calls.stream(
            connected,
            ready,
            tools,
            choice=None if may_use_tools else never,
            seconds=LIMITS[purpose].seconds,
        )
        async with aclosing(parts):
            async for part in parts:
                yield part


def can_read_web() -> bool:
    provider, name = _pick()
    return bool(provider.list_web_tools(name, may_search=False))


async def search(messages: list[Message], *, may_search: bool) -> Found:
    provider, name = _pick()
    with _explain(provider):
        connected, ready = await _prepare(provider, name, Purpose.SEARCH, messages, [])
        message, found = await calls.search(
            connected,
            ready,
            provider.list_web_tools(name, may_search=may_search),
            seconds=LIMITS[Purpose.SEARCH].seconds,
        )
    return replace(
        found, suggestions=google.read_suggestions(message) if provider is google else ""
    )


async def answer[T: BaseModel](
    purpose: Purpose, messages: list[Message], schema: type[T]
) -> Answer[T]:
    provider, name = _pick()
    with _explain(provider):
        connected, ready = await _prepare(provider, name, purpose, messages, [schema])
        return await calls.answer(connected, ready, schema, seconds=LIMITS[purpose].seconds)
