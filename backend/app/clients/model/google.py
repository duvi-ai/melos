from functools import lru_cache

import httpx2
from langchain_core.exceptions import ModelInvalidRequestError
from langchain_core.language_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import SecretStr

from app.clients.model.errors import KEY_REFUSED, NO_ANSWER
from app.clients.model.types import LIMITS, Limits, Purpose
from app.config import get_settings
from app.jobs.errors import Blocked, Outside

WRONG_KEY = "API_KEY_INVALID"
GEMINI = "gemini-"


def set_thinking(model: ChatGoogleGenerativeAI, limits: Limits) -> None:
    can_think = (
        model.profile.get("reasoning_output") if model.profile else model.model.startswith(GEMINI)
    )
    if can_think:
        model.reasoning_effort = limits.thinking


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


def read_error(error: Exception) -> Exception | None:
    if isinstance(error, httpx2.TransportError):
        return Outside(NO_ANSWER)
    if isinstance(error, ModelInvalidRequestError) and WRONG_KEY in str(error):
        return Blocked(KEY_REFUSED)
    return None
