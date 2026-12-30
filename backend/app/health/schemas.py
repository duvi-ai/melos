from typing import Literal

from app.schemas import Out

Problem = Literal["REEMBED_NEEDED"]


class Ready(Out):
    ready: bool
