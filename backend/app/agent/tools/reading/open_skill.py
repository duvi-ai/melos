from typing import Annotated

from pydantic import Field

from app.agent.page.texts import SkillName, read_skill
from app.agent.tools import AgentTool, Work
from app.schemas import Body


class OpenSkill(Body):
    name: Annotated[SkillName, Field(description="Which guide to open")]


async def _open(_: Work, given: OpenSkill) -> str:
    return read_skill(given.name)


OPEN_SKILL = AgentTool(
    name="open_skill",
    description=(
        "Open one of your guides. Do it before you give advice on that kind of work, "
        "unless it is already open above."
    ),
    input=OpenSkill,
    describe=lambda given: f"Reading its guide to {given.name}",
    run=_open,
)
