from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import Field, model_validator

from app.agent.page.views import describe_day
from app.agent.tools import AgentTool, Work
from app.agent.tools.people import find_person
from app.chat.service import changes
from app.database import AsyncSession, transaction
from app.errors import AppError
from app.launches import service as launches
from app.launches import service_parts as parts
from app.launches.schemas import PartTopic
from app.organizations import service as orgs
from app.organizations.models import Role
from app.schemas import Body, Day, Line
from app.users.models import User

NAME = "update_launch_part"


class UpdateLaunchPart(Body):
    launch_id: UUID
    person: Annotated[
        Line, Field(min_length=1, max_length=80, description="A name, or me for this person")
    ]
    do: Annotated[
        Literal["add", "leave_out", "change"],
        Field(description="change needs a topic or a day, the others take neither"),
    ]
    topic: Annotated[
        PartTopic | None, Field(description="The part they tell, in three to eight words")
    ] = None
    day: Annotated[Day | None, Field(description="The day they post, as YYYY-MM-DD")] = None

    @model_validator(mode="after")
    def check_request(self) -> Self:
        if (self.do == "change") != bool(self.topic or self.day):
            raise ValueError("Give a topic or a day with change, and only then")
        return self


async def _change(
    session: AsyncSession, work: Work, given: UpdateLaunchPart, person: User
) -> tuple[str, str]:
    owner = work.organization_id, work.user_id, given.launch_id
    opened = await launches.get(session, work.organization_id, given.launch_id)
    if given.do == "add":
        await parts.add_person(session, *owner, person.id)
        return f"{person.name} is in the launch", opened.launch.name
    part = next((post for post, author, _ in opened.posts if author.id == person.id), None)
    if part is None:
        why = " yet. Who tells what is still being decided" if opened.is_planning else ""
        raise AppError(
            "POST_NOT_FOUND",
            f"Nothing changed: {person.name} has no part in this launch{why}. Tell them so.",
            404,
        )
    if given.do == "leave_out":
        await parts.leave_out(session, *owner, part.id)
        return f"{person.name} is no longer in the launch", opened.launch.name
    await parts.change_part(session, *owner, part.id, topic=given.topic, day=given.day)
    said = [given.topic or "", describe_day(given.day) if given.day else ""]
    return f"Changed the part of {person.name}", ", ".join(line for line in said if line)


async def _update_launch_part(work: Work, given: UpdateLaunchPart) -> str:
    owner = work.organization_id, work.user_id
    async with transaction() as session:
        await orgs.require_role(session, *owner, Role.LEAD)
        person = await find_person(session, work, given.person)
        title, text = await _change(session, work, given, person)
        await changes.tell(
            session,
            *owner,
            key=work.get_key(NAME, given),
            page="launch",
            target_id=given.launch_id,
            title=title,
            text=text,
        )
    return f"{title}. {person.name} was told. They see a card for it."


UPDATE_LAUNCH_PART = AgentTool(
    name=NAME,
    description="""\
Change who tells what in a launch: add someone, leave someone out, or change the part or the day \
of someone in it. Whoever is added gets a draft by itself, and everyone is told what changed for \
them. Only a team lead, an admin or the owner may.

Use it when they ask for exactly that. Look the launch up first.""",
    input=UpdateLaunchPart,
    describe=lambda _: "Changing who tells what",
    run=_update_launch_part,
)
