from typing import Annotated, Any
from unicodedata import category

from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints, field_validator

LINE_BREAKING = {"Cc", "Zl", "Zp"}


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
