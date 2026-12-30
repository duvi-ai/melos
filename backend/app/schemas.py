from datetime import date
from typing import Annotated, Any
from unicodedata import category

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
)

LINE_BREAKING = {"Cc", "Zl", "Zp"}
MAX_TOKEN_LENGTH = 256


def _refuse_null(value: str) -> str:
    if "\0" in value:
        raise ValueError("Remove the characters that can't be shown")
    return value


def _one_line(value: str) -> str:
    if any(category(char) in LINE_BREAKING for char in value):
        raise ValueError("Use one line of text")
    return value


Text = Annotated[str, StringConstraints(strip_whitespace=True), AfterValidator(_refuse_null)]
Line = Annotated[str, StringConstraints(strip_whitespace=True), AfterValidator(_one_line)]
Day = Annotated[date, Field(ge=date(2000, 1, 1), lt=date(2100, 1, 1))]
Token = Annotated[str, Field(min_length=1, max_length=MAX_TOKEN_LENGTH)]


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    @field_validator("*")
    @classmethod
    def check_text(cls, value: Any) -> Any:
        return _refuse_null(value) if isinstance(value, str) else value


class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Data[T](BaseModel):
    data: T
