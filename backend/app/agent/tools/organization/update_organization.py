from typing import Annotated, Self

from pydantic import Field, model_validator

from app.agent.tools import AgentTool, Work, list_changes
from app.chat.service import changes
from app.database import transaction
from app.organizations.schemas import MAX_WRITING_RULES_LENGTH, OrganizationPatchIn
from app.schemas import Words

NAME = "update_organization"
LABELS = {
    "name": "Name",
    "time_zone": "Time zone",
    "writing_rules": "Rules for posts",
    "private_words": "Private words",
}


class UpdateOrganization(OrganizationPatchIn):
    writing_rules: Annotated[
        str | None,
        Field(
            max_length=MAX_WRITING_RULES_LENGTH,
            description="All the rules for everyone's posts, with the old ones that stay",
        ),
    ] = None
    private_words: Annotated[
        Words | None,
        Field(description="The whole list of words never to post, with the old ones that stay"),
    ] = None

    @model_validator(mode="after")
    def check_any(self) -> Self:
        if not self.model_dump(exclude_none=True):
            raise ValueError("Give what to change")
        return self


async def _update_organization(work: Work, given: UpdateOrganization) -> str:
    wanted = given.model_dump(exclude_none=True)
    async with transaction() as session:
        await changes.make(
            session,
            work.organization_id,
            work.user_id,
            key=work.get_key(NAME, given),
            page="settings",
            target_id=work.organization_id,
            wanted=wanted,
            title="Changed the organization",
            text=list_changes(LABELS, wanted),
        )
    return "Changed for everyone. They see a card for it, with Undo."


UPDATE_ORGANIZATION = AgentTool(
    name=NAME,
    description="""\
Change the settings of the whole organization: its name, its time zone, its rules for posts, or \
its private words. It counts for everyone's posts from then on, and only an admin or the owner may.

Use it when they ask for a rule or a word for everyone.
Not for what only this person wants, use remember or update_profile.""",
    input=UpdateOrganization,
    describe=lambda _: "Changing the settings",
    run=_update_organization,
)
