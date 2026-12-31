from typing import Annotated, Self
from uuid import UUID

from pydantic import Field, model_validator

from app.agent.page.views import describe_day
from app.agent.tools import AgentTool, Work
from app.chat.service import changes
from app.database import AsyncSession, transaction
from app.launches import service as launches
from app.launches import service_parts as parts
from app.launches.schemas import Facts, LaunchName
from app.organizations import service as orgs
from app.organizations.models import Role
from app.schemas import Body, Day

NAME = "update_launch"


class UpdateLaunch(Body):
    launch_id: UUID
    name: LaunchName | None = None
    day: Annotated[Day | None, Field(description="The day it goes public, as YYYY-MM-DD")] = None
    facts: Annotated[
        Facts | None,
        Field(description="Everything that is true about it, with the old lines that stay"),
    ] = None
    delete: Annotated[bool, Field(description="True to delete it for good")] = False
    plan_again: Annotated[
        bool, Field(description="True to try again to share it out, after that failed")
    ] = False

    @model_validator(mode="after")
    def check_request(self) -> Self:
        changed = any((self.name, self.day, self.facts))
        if [changed, self.delete, self.plan_again].count(True) != 1:
            raise ValueError("Give what to change, or delete, or plan_again, and only one of them")
        return self


async def _change(session: AsyncSession, work: Work, given: UpdateLaunch) -> tuple[str, str]:
    owner = work.organization_id, work.user_id, given.launch_id
    launch = (await launches.get(session, work.organization_id, given.launch_id)).launch
    if given.delete:
        text = launch.name
        await parts.delete(session, *owner)
        return "Deleted a launch", text
    if given.plan_again:
        await launches.plan_again(session, work.organization_id, given.launch_id)
        return "Sharing out the launch again", launch.name
    opened = await parts.change(session, *owner, name=given.name, day=given.day, facts=given.facts)
    return "Changed a launch", f"{opened.launch.name}, {describe_day(opened.launch.day)}"


async def _update_launch(work: Work, given: UpdateLaunch) -> str:
    owner = work.organization_id, work.user_id
    async with transaction() as session:
        await orgs.require_role(session, *owner, Role.LEAD)
        title, text = await _change(session, work, given)
        await changes.tell(
            session,
            *owner,
            key=work.get_key(NAME, given),
            page="launches" if given.delete else "launch",
            target_id=given.launch_id,
            title=title,
            text=text,
        )
    return f"{title}. Everyone in it was told what changed for them. They see a card for it."


UPDATE_LAUNCH = AgentTool(
    name=NAME,
    description="""\
Change the name, the day or the facts of a launch, delete it, or try again to share it out. The \
posts in it move along with the day, and are written again when a fact changes. Everyone in it is \
told. Only a team lead, an admin or the owner may.

Use it when they ask for exactly that. Look the launch up first.
Not for who tells what, use update_launch_part. This can't be undone, so when it isn't clear \
which launch they mean, ask.""",
    input=UpdateLaunch,
    describe=lambda _: "Changing the launch",
    run=_update_launch,
)
