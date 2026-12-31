from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Annotated

from pydantic import Field

from app.agent.tools import AgentTool, Work
from app.errors import AppError
from app.schemas import Body, Text


@dataclass
class Finished:
    message: str = ""
    is_done: bool = False


class Finish(Body):
    message: Annotated[
        Text,
        Field(
            max_length=1200,
            description="What you tell them, or empty when there is nothing worth telling",
        ),
    ] = ""


def offer_finish(
    finished: Finished, *, must_tell: Callable[[], Awaitable[bool]]
) -> AgentTool[Finish]:
    async def finish(_: Work, given: Finish) -> str:
        if not given.message and await must_tell():
            raise AppError(
                "NOT_TOLD", "You changed their plan, so tell them what and why in the message.", 422
            )
        finished.message = given.message
        finished.is_done = True
        return "Finished."

    return AgentTool(
        name="finish",
        description=(
            "End your work, once, last. With a message if you changed something or they need to "
            "know something. Without one if not, which is the usual end."
        ),
        input=Finish,
        describe=lambda _: "Finishing",
        run=finish,
    )
