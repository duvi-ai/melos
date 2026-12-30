from typing import Literal

from app.schemas import Out

Problem = Literal["REEMBED_NEEDED", "EMBEDDING_FAILING", "MODEL_BLOCKED"]


class Ready(Out):
    ready: bool
