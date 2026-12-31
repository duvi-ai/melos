from functools import lru_cache
from typing import Any

import httpx
import ollama
from langchain_core.language_models import BaseChatModel
from langchain_ollama import ChatOllama

from app.clients.model.errors import FAILED, NO_ANSWER, read_status
from app.clients.model.types import LIMITS, Purpose
from app.config import get_settings
from app.jobs.errors import Blocked, Outside

WINDOW_TOKENS = 32_768
SHOW_SECONDS = 10
NO_TOOLS = "does not support tools"


def _choose_window() -> int:
    return get_settings().model_context_tokens or WINDOW_TOKENS


@lru_cache
def connect(name: str, purpose: Purpose) -> BaseChatModel:
    return ChatOllama(
        model=name,
        base_url=get_settings().model_base_url,
        num_ctx=_choose_window(),
        num_predict=LIMITS[purpose].output_tokens,
    )


async def read_window(name: str) -> int:
    async with ollama.AsyncClient(get_settings().model_base_url, timeout=SHOW_SECONDS) as client:
        shown = await client.show(name)
    longest = [
        value for key, value in (shown.modelinfo or {}).items() if key.endswith(".context_length")
    ]
    return min([_choose_window(), *longest])


async def check_size(name: str, purpose: Purpose, tokens: int) -> None:
    window = await read_window(name)
    if tokens + LIMITS[purpose].output_tokens > window:
        raise Blocked(f"The model in MODEL can only read {window} tokens. Choose one with more")


def list_web_tools(_: str, *, may_search: bool) -> list[dict[str, Any]]:
    return []


def read_error(error: Exception) -> Exception | None:
    if isinstance(error, ollama.ResponseError):
        if NO_TOOLS in error.error:
            return Blocked("The model in MODEL can't use tools. Choose one that can")
        return read_status(error.status_code) if error.status_code > 0 else Outside(FAILED)
    if isinstance(error, httpx.TransportError | ConnectionError):
        return Outside(NO_ANSWER)
    return None
