from typing import Annotated, Self

from pydantic import Field, model_validator

from app.agent.tools import AgentTool, Work, list_changes
from app.agent.tools.people import find_person
from app.chat.service import changes
from app.database import AsyncSession, transaction
from app.errors import AppError
from app.organizations import service as orgs
from app.organizations.schemas import RoleLiteral
from app.schemas import Body, Line
from app.users.schemas import MAX_NAME_LENGTH

NAME = "update_member"
LABELS = {"role": "Role", "team": "Team", "job_title": "Job"}


class UpdateMember(Body):
    person: Annotated[Line, Field(min_length=1, max_length=80, description="Their name")]
    role: RoleLiteral | None = None
    team: Annotated[
        Line | None,
        Field(max_length=MAX_NAME_LENGTH, description="The name of a team, or none for no team"),
    ] = None
    job_title: Annotated[Line | None, Field(max_length=MAX_NAME_LENGTH)] = None

    @model_validator(mode="after")
    def check_any(self) -> Self:
        if len(self.model_dump(exclude_none=True)) < 2:
            raise ValueError("Give the person and what to change")
        return self


async def find_team(session: AsyncSession, work: Work, name: str) -> str:
    teams = [team for team, _ in await orgs.list_teams(session, work.organization_id)]
    found = next((team for team in teams if team.name.casefold() == name.casefold()), None)
    if found is None:
        names = ", ".join(team.name for team in teams) or "none yet"
        raise AppError("TEAM_NOT_FOUND", f"There is no team {name}. The teams: {names}.", 404)
    return str(found.id)


async def _update_member(work: Work, given: UpdateMember) -> str:
    async with transaction() as session:
        person = await find_person(session, work, given.person)
        wanted = given.model_dump(exclude={"person", "team"}, exclude_none=True)
        if given.team:
            wanted["team_id"] = (
                None if given.team == "none" else await find_team(session, work, given.team)
            )
        await changes.make(
            session,
            work.organization_id,
            work.user_id,
            key=work.get_key(NAME, given),
            page="people",
            target_id=person.id,
            wanted=wanted,
            title=f"Changed {person.name}",
            text=list_changes(LABELS, given.model_dump(exclude={"person"}, exclude_none=True)),
        )
    return "Changed. They see a card for it, with Undo."


UPDATE_MEMBER = AgentTool(
    name=NAME,
    description="""\
Change the role, the team or the job of someone in the organization. Only an admin or the owner \
may, and only the owner makes someone an admin or an owner.

Use it when they ask for exactly that.
Not for this person's own job, use update_profile. Nobody can be invited or removed here: that \
is done on the page People.""",
    input=UpdateMember,
    describe=lambda _: "Changing a member",
    run=_update_member,
)
