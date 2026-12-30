from typing import Annotated, Self
from uuid import UUID

from pydantic import Field, model_validator

from app.agent.tools import AgentTool, Work
from app.chat import service as chat
from app.database import transaction
from app.notes import service as notes
from app.notes.schemas import MAX_NOTE_LENGTH
from app.schemas import Body

NAME = "remember"


class Remember(Body):
    note: Annotated[
        str, Field(max_length=MAX_NOTE_LENGTH, description="One fact, in one plain sentence")
    ] = ""
    note_id: Annotated[
        UUID | None, Field(description="The id of a note you have, to change or forget it")
    ] = None
    forget: Annotated[bool, Field(description="True to delete the note with note_id")] = False

    @model_validator(mode="after")
    def check_request(self) -> Self:
        if self.forget and (self.note_id is None or self.note):
            raise ValueError("To forget a note, give only its note_id")
        if not self.forget and not self.note:
            raise ValueError("Give the note to keep")
        return self


async def _remember(work: Work, given: Remember) -> str:
    owner = work.organization_id, work.user_id
    key = work.get_key(NAME, given)
    async with transaction() as session:
        if given.note_id is None:
            added = await notes.add_note(session, *owner, given.note)
            await chat.add_action(
                session,
                *owner,
                key=key,
                kind="note_added",
                target_id=added.id,
                after={"text": given.note},
            )
            return f"Kept as note {added.id}."
        before = {"text": (await notes.get_note(session, *owner, given.note_id)).text}
        if given.forget:
            await notes.delete_note(session, *owner, given.note_id)
            await chat.add_action(
                session,
                *owner,
                key=key,
                kind="note_forgotten",
                target_id=given.note_id,
                before=before,
            )
            return "Forgotten."
        await notes.update_note(session, *owner, given.note_id, given.note)
        await chat.add_action(
            session,
            *owner,
            key=key,
            kind="note_changed",
            target_id=given.note_id,
            before=before,
            after={"text": given.note},
        )
        return "Changed."


REMEMBER = AgentTool(
    name=NAME,
    description="""\
Keep one short fact about this person for good, or change or forget one you have. They see \
every note in their Profile.

Keep: how they like to write, what they never want, plans and wishes that will still matter in \
a month.
Leave out: what is only about today, what an update, their job or the words about them already \
say, and anything they didn't tell you in this chat.

If a note you have says nearly the same, change that one instead of adding another.""",
    input=Remember,
    describe=lambda given: "Forgetting a note" if given.forget else "Writing a note",
    run=_remember,
)
