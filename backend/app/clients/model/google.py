from functools import lru_cache
from typing import Any

import httpx2
from langchain_core.exceptions import ModelInvalidRequestError
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import SecretStr

from app.clients.model.errors import KEY_REFUSED, NO_ANSWER
from app.clients.model.types import LIMITS, Limits, Purpose
from app.config import get_settings
from app.jobs.errors import Blocked, Outside

WRONG_KEY = "API_KEY_INVALID"
GEMINI = "gemini-"
READ_PAGES: dict[str, Any] = {"url_context": {}}


def set_thinking(model: ChatGoogleGenerativeAI, limits: Limits) -> None:
    can_think = (
        model.profile.get("reasoning_output") if model.profile else model.model.startswith(GEMINI)
    )
    if can_think:
        model.reasoning_effort = limits.thinking
        model.include_thoughts = limits.shows_thinking


@lru_cache
def connect(name: str, purpose: Purpose) -> BaseChatModel:
    settings = get_settings()
    limits = LIMITS[purpose]
    model = ChatGoogleGenerativeAI(
        model=name,
        api_key=SecretStr(settings.model_api_key),
        base_url=settings.model_base_url or None,
        max_tokens=limits.output_tokens,
        max_retries=0,
    )
    set_thinking(model, limits)
    return model


def list_web_tools(name: str, *, may_search: bool) -> list[dict[str, Any]]:
    if not name.startswith(GEMINI):
        return []
    return [READ_PAGES, {"google_search": {}}] if may_search else [READ_PAGES]


def read_suggestions(message: AIMessage) -> str:
    grounding = message.response_metadata.get("grounding_metadata") or {}
    return (grounding.get("search_entry_point") or {}).get("rendered_content") or ""


def read_error(error: Exception) -> Exception | None:
    if isinstance(error, httpx2.TransportError):
        return Outside(NO_ANSWER)
    if isinstance(error, ModelInvalidRequestError) and WRONG_KEY in str(error):
        return Blocked(KEY_REFUSED)
    return None
