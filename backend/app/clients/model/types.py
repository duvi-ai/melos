from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel


class Purpose(StrEnum):
    CHAT = "chat"
    DRAFT = "draft"
    READ = "read"
    PLAN = "plan"
    SUMMARY = "summary"
    SEARCH = "search"


@dataclass(frozen=True)
class Limits:
    thinking: Literal["low", "medium"]
    output_tokens: int
    seconds: int
    shows_thinking: bool = False


LIMITS = {
    Purpose.CHAT: Limits(thinking="medium", output_tokens=8_000, seconds=120, shows_thinking=True),
    Purpose.DRAFT: Limits(thinking="low", output_tokens=16_000, seconds=300),
    Purpose.READ: Limits(thinking="low", output_tokens=8_000, seconds=120),
    Purpose.PLAN: Limits(thinking="medium", output_tokens=16_000, seconds=180),
    Purpose.SUMMARY: Limits(thinking="low", output_tokens=16_000, seconds=300),
    Purpose.SEARCH: Limits(thinking="low", output_tokens=8_000, seconds=60),
}


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]
    problem: str | None = None


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    input: type[BaseModel]


@dataclass(frozen=True)
class Rules:
    text: str


@dataclass(frozen=True)
class FromPerson:
    text: str
    ends_reused: bool = False


@dataclass(frozen=True)
class FromModel:
    text: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    original: Any = field(default=None, repr=False)


@dataclass(frozen=True)
class FromTool:
    call_id: str
    text: str


Message = Rules | FromPerson | FromModel | FromTool


@dataclass(frozen=True)
class Usage:
    input_tokens: int | None = None
    cached_tokens: int | None = None
    cache_write_tokens: int | None = None
    output_tokens: int | None = None

    def __add__(self, other: "Usage") -> "Usage":
        def add(one: int | None, two: int | None) -> int | None:
            return None if one is None and two is None else (one or 0) + (two or 0)

        return Usage(
            input_tokens=add(self.input_tokens, other.input_tokens),
            cached_tokens=add(self.cached_tokens, other.cached_tokens),
            cache_write_tokens=add(self.cache_write_tokens, other.cache_write_tokens),
            output_tokens=add(self.output_tokens, other.output_tokens),
        )


@dataclass(frozen=True)
class Thought:
    text: str


@dataclass(frozen=True)
class Source:
    url: str
    title: str


@dataclass(frozen=True)
class Found:
    text: str
    sources: list[Source]
    suggestions: str
    usage: Usage


@dataclass(frozen=True)
class Reply:
    message: FromModel
    usage: Usage


@dataclass(frozen=True)
class Answer[T: BaseModel]:
    value: T
    usage: Usage
