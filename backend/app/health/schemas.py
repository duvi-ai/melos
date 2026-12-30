from typing import Literal

from app.schemas import Out

Problem = Literal["REEMBED_NEEDED", "EMBEDDING_FAILING"]


class Ready(Out):
    ready: bool
