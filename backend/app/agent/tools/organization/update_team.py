from typing import Annotated, Self
from uuid import UUID

from pydantic import Field, model_validator

from app.agent.tools import AgentTool, Work
from app.agent.tools.organization.update_member import find_team
from app.chat.service import changes
from app.database import transaction
from app.organizations import service as orgs
from app.organizations.models import Role
from app.schemas import Body, Line
from app.users.schemas import MAX_NAME_LENGTH

NAME = "update_team"
TeamName = Annotated[Line, Field(min_length=1, max_length=MAX_NAME_LENGTH)]


class UpdateTeam(Body):
    team: Annotated[
        TeamName | None, Field(description="The team there is. Leave it out to add a new one")
    ] = None
    name: Annotated[TeamName | None, Field(description="The new name")] = None
    delete: Annotated[
        bool, Field(description="True to delete the team. Its people stay, without a team")
    ] = False

    @model_validator(mode="after")
    def check_request(self) -> Self:
        if bool(self.name) == self.delete or (self.delete and not self.team):
            raise ValueError("Give the new name, or the team to delete")
        return self


async def _update_team(work: Work, given: UpdateTeam) -> str:
    owner = work.organization_id, work.user_id
    async with transaction() as session:
        await orgs.require_role(session, *owner, Role.ADMIN)
        team_id = UUID(await find_team(session, work, given.team)) if given.team else None
        if team_id is None:
            team_id = (await orgs.create_team(session, work.organization_id, given.name or "")).id
            title = "Added a team"
        elif given.delete:
            await orgs.delete_team(session, work.organization_id, team_id)
            title = "Deleted a team"
        else:
            await orgs.update_team(session, work.organization_id, team_id, given.name or "")
            title = "Renamed a team"
        await changes.tell(
            session,
            *owner,
            key=work.get_key(NAME, given),
            page="people",
            target_id=team_id,
            title=title,
            text=given.name or given.team or "",
        )
    return f"{title}. They see a card for it."


UPDATE_TEAM = AgentTool(
    name=NAME,
    description="""\
Add a team, rename one, or delete one. Only an admin or the owner may.

Use it when they ask for exactly that. To put someone in a team, use update_member.""",
    input=UpdateTeam,
    describe=lambda _: "Changing the teams",
    run=_update_team,
)
