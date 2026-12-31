from functools import lru_cache
from typing import Any

import openai
from langchain_core.language_models import BaseChatModel
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from app.clients.model.errors import OUT_OF_MONEY
from app.clients.model.types import LIMITS, Purpose
from app.clients.openai import is_out_of_money
from app.config import get_settings
from app.jobs.errors import Blocked

NO_KEY = "none"
CACHE_MARK = {"prompt_cache_breakpoint": {"mode": "explicit"}}


@lru_cache
def connect(name: str, purpose: Purpose) -> BaseChatModel:
    settings = get_settings()
    limits = LIMITS[purpose]
    key = SecretStr(settings.model_api_key or NO_KEY)
    if settings.model_base_url:
        return ChatOpenAI(
            model=name,
            api_key=key,
            base_url=settings.model_base_url,
            max_retries=0,
            use_responses_api=False,
            stream_usage=True,
            extra_body={"max_tokens": limits.output_tokens},
        )
    model = ChatOpenAI(
        model=name,
        api_key=key,
        max_retries=0,
        max_completion_tokens=limits.output_tokens,
        use_responses_api=True,
        store=False,
        include=["reasoning.encrypted_content"],
    )
    if limits.thinking in (model.profile or {}).get("reasoning_effort_levels", []):
        model.reasoning_effort = limits.thinking
    return model


def list_web_tools(_: str, *, may_search: bool) -> list[dict[str, Any]]:
    return [] if get_settings().model_base_url else [{"type": "web_search"}]


def read_error(error: Exception) -> Exception | None:
    if isinstance(error, openai.RateLimitError) and is_out_of_money(error):
        return Blocked(OUT_OF_MONEY)
    return None
