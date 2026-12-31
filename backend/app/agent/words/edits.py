from collections.abc import Sequence
from itertools import pairwise
from typing import Annotated

from pydantic import Field

from app.agent.page.texts import level
from app.errors import AppError
from app.schemas import Body


class Change(Body):
    find: Annotated[
        str,
        Field(
            min_length=1,
            max_length=3000,
            description="The exact words to replace, with enough around them to be there once",
        ),
    ]
    replace: Annotated[
        str, Field(max_length=3000, description="The words to put there. Empty takes them out")
    ]


def _refuse(message: str) -> AppError:
    return AppError("VALIDATION_FAILED", f"{message} Nothing was changed.", 422)


def _find(text: str, words: str) -> tuple[int, int]:
    start = text.find(words)
    shown = words if len(words) <= 80 else f"{words[:80]}..."
    if start < 0:
        raise _refuse(f'"{shown}" is not in the post. Copy the words exactly as they are there.')
    if text.find(words, start + 1) >= 0:
        raise _refuse(f'"{shown}" is in the post more than once. Include more words around it.')
    return start, start + len(words)


def apply(text: str, changes: Sequence[Change]) -> str:
    levelled = level(text)
    places = sorted(
        ((*_find(levelled, level(change.find)), change.replace) for change in changes),
        key=lambda place: place[0],
    )
    if any(one[1] > other[0] for one, other in pairwise(places)):
        raise _refuse("Two of the changes touch the same words. Make them one change.")
    for start, end, words in reversed(places):
        text = text[:start] + words + text[end:]
    text = text.strip()
    if not text:
        raise _refuse("That would leave the post empty.")
    return text
