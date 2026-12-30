from collections.abc import AsyncGenerator, Generator
from contextlib import aclosing, contextmanager
from types import ModuleType

from langchain_core.exceptions import ModelRefusalError
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage
from pydantic import BaseModel

from app.clients.model import anthropic, calls, google, ollama, openai, openrouter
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
    FromModel,
    FromPerson,
    FromTool,
    Message,
    Purpose,
    Reply,
    Rules,
    Tool,
    ToolCall,
    Usage,
)
from app.config import get_settings
from app.jobs.errors import Blocked, Outside

__all__ = [
    "Answer",
    "CutOff",
    "FromModel",
    "FromPerson",
    "FromTool",
    "Message",
    "Purpose",
    "Refused",
    "Reply",
    "Rules",
    "Tool",
    "ToolCall",
    "Unfit",
    "Unusable",
    "Usage",
    "answer",
    "stream",
]

PROVIDERS: dict[str, ModuleType] = {
    "anthropic": anthropic,
    "openai": openai,
    "google": google,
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


async def _prepare(
    provider: ModuleType,
    name: str,
    purpose: Purpose,
    messages: list[Message],
    schemas: list[type[BaseModel]],
) -> tuple[BaseChatModel, list[BaseMessage]]:
    ready = [calls.to_langchain(message) for message in messages]
    if provider is ollama:
        await ollama.check_size(name, purpose, calls.estimate_tokens(messages, schemas))
    if provider is anthropic:
        ready = anthropic.mark_for_cache(ready)
    return provider.connect(name, purpose), ready


async def stream(
    purpose: Purpose, messages: list[Message], tools: list[Tool]
) -> AsyncGenerator[str | Reply]:
    provider, name = _pick()
    with _explain(provider):
        connected, ready = await _prepare(
            provider, name, purpose, messages, [tool.input for tool in tools]
        )
        parts = calls.stream(connected, ready, tools, seconds=LIMITS[purpose].seconds)
        async with aclosing(parts):
            async for part in parts:
                yield part


async def answer[T: BaseModel](
    purpose: Purpose, messages: list[Message], schema: type[T]
) -> Answer[T]:
    provider, name = _pick()
    with _explain(provider):
        connected, ready = await _prepare(provider, name, purpose, messages, [schema])
        return await calls.answer(connected, ready, schema, seconds=LIMITS[purpose].seconds)
