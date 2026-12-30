import math
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime

from langchain_core.exceptions import (
    IncompleteStreamError,
    ModelAPIError,
    ModelAuthenticationError,
    ModelConnectionError,
    ModelNotFoundError,
    ModelPermissionDeniedError,
    ModelRateLimitError,
    ModelTimeoutError,
)

from app.clients.model.types import Usage
from app.jobs.errors import Blocked, Final, Outside, TryLater

KEY_REFUSED = "The provider refused MODEL_API_KEY. Check it, or make a new one"
OUT_OF_MONEY = (
    "The account behind MODEL_API_KEY is out of money or at its spending limit. "
    "Add credit, or raise the limit"
)
NO_MODEL = "The provider doesn't know the model in MODEL. Check its name, and what the key may use"
NO_ANSWER = "The model can't be reached. Check MODEL_BASE_URL, and this server's connection"
TOO_SLOW = "The model took too long to answer"
FAILED = "The model's provider had an error"


class Unusable(Final):
    def __init__(self, reason: str, usage: Usage) -> None:
        super().__init__(reason)
        self.usage = usage


class Refused(Unusable):
    pass


class CutOff(Unusable):
    pass


class Unfit(Unusable):
    pass


def read_wait(value: str | None) -> timedelta | None:
    if not value:
        return None
    try:
        seconds = float(value)
    except ValueError:
        try:
            moment = parsedate_to_datetime(value)
        except ValueError:
            return None
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=UTC)
        seconds = (moment - datetime.now(UTC)).total_seconds()
    return timedelta(seconds=max(0.0, seconds)) if math.isfinite(seconds) else None


def read_status(status: int, headers: Mapping[str, str] | None = None) -> Exception | None:
    if status in {401, 403}:
        return Blocked(KEY_REFUSED)
    if status == 402:
        return Blocked(OUT_OF_MONEY)
    if status == 404:
        return Blocked(NO_MODEL)
    if status == 429:
        return TryLater(read_wait((headers or {}).get("retry-after")))
    if status == 408 or status >= 500:
        return Outside(FAILED)
    return None


def _read_headers(error: Exception) -> Mapping[str, str] | None:
    response = getattr(error, "response", None)
    return getattr(response, "headers", None)


def read_known(error: Exception) -> Exception | None:
    match error:
        case ModelRateLimitError():
            return read_status(429, _read_headers(error))
        case ModelAuthenticationError() | ModelPermissionDeniedError():
            return Blocked(KEY_REFUSED)
        case ModelNotFoundError():
            return Blocked(NO_MODEL)
        case ModelConnectionError() | ModelTimeoutError():
            return Outside(NO_ANSWER)
        case ModelAPIError() | IncompleteStreamError():
            return Outside(FAILED)
    return None
