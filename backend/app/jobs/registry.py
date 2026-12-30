from collections.abc import Callable, Coroutine
from dataclasses import dataclass
from enum import StrEnum
from importlib import import_module
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from app.jobs.models import Job


class Lane(StrEnum):
    NOW = "now"
    MAIL = "mail"
    WRITE = "write"
    PLAN = "plan"


LANE_LIMITS: dict[Lane, int] = {
    Lane.NOW: 8,
    Lane.MAIL: 4,
    Lane.WRITE: 4,
    Lane.PLAN: 4,
}

type Handler = Callable[["Job"], Coroutine[Any, Any, None]]


@dataclass(frozen=True)
class RegisteredHandler:
    kind: str
    lane: Lane
    repeats: bool
    daily: bool
    function: Handler


APP = Path(__file__).parent.parent

_HANDLERS: dict[str, RegisteredHandler] = {}


def load_handlers() -> None:
    for path in sorted(APP.glob("*/tasks.py")):
        import_module(f"app.{path.parent.name}.tasks")


def handles(
    kind: str,
    *,
    lane: Lane,
    repeats: bool = False,
    daily: bool = False,
) -> Callable[[Handler], Handler]:
    def decorator(function: Handler) -> Handler:
        existing = _HANDLERS.get(kind)
        if existing is not None and existing.function is not function:
            raise ValueError(f"Handler already registered for {kind}")
        _HANDLERS[kind] = RegisteredHandler(
            kind=kind,
            lane=lane,
            repeats=repeats,
            daily=daily,
            function=function,
        )
        return function

    return decorator


def get(kind: str) -> RegisteredHandler:
    handler = _HANDLERS.get(kind)
    if handler is None:
        raise KeyError(f"No handler registered for {kind}")
    return handler


def lookup(kind: str) -> RegisteredHandler | None:
    return _HANDLERS.get(kind)


def repeating_kinds() -> list[str]:
    return [entry.kind for entry in _HANDLERS.values() if entry.repeats]


def daily_kinds() -> list[str]:
    return [entry.kind for entry in _HANDLERS.values() if entry.daily]
