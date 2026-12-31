from typing import Annotated
from uuid import UUID

from pydantic import Field

from app.agent.tools import AgentTool, Work
from app.chat.service import changes
from app.database import transaction
from app.schemas import Body
from app.updates import service as updates

NAME = "delete_update"


class DeleteUpdate(Body):
    update_id: Annotated[UUID, Field(description="An update this person sent")]


async def _delete_update(work: Work, given: DeleteUpdate) -> str:
    owner = work.organization_id, work.user_id
    async with transaction() as session:
        update, _, _ = await updates.get(session, work.organization_id, given.update_id)
        headline = update.headline
        await updates.delete(session, *owner, given.update_id)
        await changes.tell(
            session,
            *owner,
            key=work.get_key(NAME, given),
            page="updates",
            target_id=given.update_id,
            title="Deleted an update",
            text=headline,
        )
    return "Deleted for good. They see a card for it."


DELETE_UPDATE = AgentTool(
    name=NAME,
    description="""\
Delete an update this person sent, for everyone and for good.

Use it when they ask for exactly that. This can't be undone, so when it isn't clear which one \
they mean, ask.""",
    input=DeleteUpdate,
    describe=lambda _: "Deleting the update",
    run=_delete_update,
)
