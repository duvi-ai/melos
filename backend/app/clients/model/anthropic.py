from functools import lru_cache

import anthropic
from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel
from pydantic import SecretStr

from app.clients.model.errors import read_status
from app.clients.model.types import LIMITS, Purpose
from app.config import get_settings

CACHE_MARK = {"cache_control": {"type": "ephemeral"}}
WITH_ROUNDS = {Purpose.CHAT, Purpose.DRAFT}
NO_TOOL_NOW = {"type": "none"}


@lru_cache
def connect(name: str, purpose: Purpose) -> BaseChatModel:
    settings = get_settings()
    limits = LIMITS[purpose]
    model = ChatAnthropic(
        model_name=name,
        api_key=SecretStr(settings.model_api_key),
        base_url=settings.model_base_url or None,
        max_tokens_to_sample=limits.output_tokens,
        max_retries=0,
        timeout=None,
        stop=None,
        model_kwargs=CACHE_MARK if purpose in WITH_ROUNDS else {},
    )
    if limits.thinking in (model.profile or {}).get("reasoning_effort_levels", []):
        model.reasoning_effort = limits.thinking
    return model


def read_error(error: Exception) -> Exception | None:
    if isinstance(error, anthropic.APIStatusError):
        return read_status(error.status_code, error.response.headers)
    return None
