from typing import Annotated

from fastapi import Depends, Query

from app.auth.dependencies import CurrentUser
from app.schemas import Text
from app.search import service as search


async def read_question(
    _: CurrentUser,
    query: Annotated[Text | None, Query(max_length=160)] = None,
) -> search.Question | None:
    return await search.read_question(query) if query else None


CurrentQuestion = Annotated[search.Question | None, Depends(read_question)]
