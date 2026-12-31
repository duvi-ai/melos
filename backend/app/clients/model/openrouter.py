from functools import lru_cache
from typing import Any

import httpx
from langchain_core.language_models import BaseChatModel
from langchain_openrouter import ChatOpenRouter
from openrouter.errors import NoResponseError, OpenRouterError
from openrouter.utils import BackoffStrategy, RetryConfig
from pydantic import SecretStr

from app.clients.model.errors import FAILED, NO_ANSWER, read_status
from app.clients.model.types import LIMITS, Purpose
from app.config import get_settings
from app.jobs.errors import Outside

NO_RETRIES = RetryConfig("none", BackoffStrategy(0, 0, 0, 0), retry_connection_errors=False)
APP_NAME = "Melos"
APP_URL = "https://github.com/duvi-ai/melos"


@lru_cache
def connect(name: str, purpose: Purpose) -> BaseChatModel:
    settings = get_settings()
    limits = LIMITS[purpose]
    model = ChatOpenRouter(
        model=name,
        api_key=SecretStr(settings.model_api_key),
        base_url=settings.model_base_url or None,
        max_tokens=limits.output_tokens,
        max_retries=0,
        model_kwargs={"retries": NO_RETRIES},
        app_title=APP_NAME,
        app_url=APP_URL,
    )
    if limits.thinking in (model.profile or {}).get("reasoning_effort_levels", []):
        model.reasoning = {"effort": limits.thinking}
    return model


def list_web_tools(_: str, *, may_search: bool) -> list[dict[str, Any]]:
    return []


def read_error(error: Exception) -> Exception | None:
    if isinstance(error, OpenRouterError):
        return read_status(error.status_code, error.headers)
    if isinstance(error, httpx.TransportError | NoResponseError):
        return Outside(NO_ANSWER)
    if type(error) is ValueError:
        return Outside(FAILED)
    return None
