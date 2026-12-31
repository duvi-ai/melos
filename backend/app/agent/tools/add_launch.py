from typing import Annotated

from pydantic import Field

from app.agent.tools import AgentTool, Work
from app.agent.views import describe_day
from app.chat import service as chat
from app.database import transaction
from app.errors import AppError
from app.launches import service as launches
from app.launches.schemas import Facts, LaunchName
from app.organizations import service as orgs
from app.organizations.models import Role
from app.schemas import Body, Day

NAME = "add_launch"


class AddLaunch(Body):
    name: Annotated[LaunchName, Field(description="What is launched, in a few words")]
    day: Annotated[Day, Field(description="The day it goes public, as YYYY-MM-DD")]
    facts: Annotated[
        Facts,
        Field(
            description="What is true about it, one fact on each line: what it does, for whom, "
            "what it costs. Only what an update or the person says, because posts claim nothing "
            "else"
        ),
    ]


async def _add_launch(work: Work, given: AddLaunch) -> str:
    owner = work.organization_id, work.user_id
    async with transaction() as session:
        member = await orgs.get_member(session, *owner)
        if not orgs.has_role(member, Role.LEAD):
            raise AppError(
                "FORBIDDEN",
                "Only a team lead, an admin or the owner can add a launch. Tell them to ask one.",
                403,
            )
        opened = await launches.add(
            session, *owner, name=given.name, day=given.day, facts=given.facts
        )
        await chat.add_action(
            session,
            *owner,
            key=work.get_key(NAME, given),
            kind="launch_added",
            target_id=opened.launch.id,
            after={"name": given.name, "day": given.day.isoformat()},
        )
    return (
        f"Added for {describe_day(given.day)}. Who tells what is being planned by itself and takes "
        "about a minute. They see a card that opens the launch."
    )


ADD_LAUNCH = AgentTool(
    name=NAME,
    description="""\
Add a launch: one announcement that several people tell, each their own part. It gives everyone \
who worked on it a post and writes the drafts by itself, so don't call plan or write for it as \
well.

Use it when they ask for a launch, or want the team to announce something together. Look up the \
updates about it first and take the facts from them. If they name no day, take today.
Not for one post by this person alone, use plan or write.""",
    input=AddLaunch,
    describe=lambda _: "Adding the launch",
    run=_add_launch,
)
