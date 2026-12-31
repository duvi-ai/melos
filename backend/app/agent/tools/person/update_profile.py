from typing import Annotated, Self
from uuid import UUID

from pydantic import Field, model_validator

from app.agent.tools import AgentTool, Work, list_changes
from app.chat.service import changes
from app.database import AsyncSession, transaction
from app.profiles import service as profiles
from app.profiles.schemas import MAX_SAMPLE_LENGTH, ProfilePatchIn
from app.schemas import Words
from app.users.schemas import MePatchIn

NAME = "update_profile"
LABELS = {
    "name": "Name",
    "time_zone": "Time zone",
    "job_title": "Job",
    "about": "About you",
    "banned_words": "Words you never use",
    "writes_posts": "Melos writes posts for you",
}


class UpdateProfile(ProfilePatchIn, MePatchIn):
    banned_words: Annotated[
        Words | None,
        Field(description="The whole list of words they never use, with the old ones that stay"),
    ] = None
    writes_posts: Annotated[
        bool | None, Field(description="Whether you write posts for them without being asked")
    ] = None
    add_sample: Annotated[
        str | None,
        Field(
            min_length=1,
            max_length=MAX_SAMPLE_LENGTH,
            description="A text they wrote themselves, word for word, that shows how they write",
        ),
    ] = None
    delete_sample_id: Annotated[
        UUID | None, Field(description="A sample from look_up to delete for good")
    ] = None

    @model_validator(mode="after")
    def check_request(self) -> Self:
        given = self.model_dump(exclude_none=True)
        samples = {"add_sample", "delete_sample_id"} & given.keys()
        if not given or (samples and len(given) > 1):
            raise ValueError("Give what to change. A sample goes in a call of its own")
        return self


async def _update_samples(session: AsyncSession, work: Work, given: UpdateProfile) -> str:
    owner = work.organization_id, work.user_id
    sample_id = given.delete_sample_id
    if sample_id is None:
        title, text = "Kept a text that shows how you write", given.add_sample or ""
        target_id = (await profiles.add_sample(session, *owner, text)).id
    else:
        kept = {sample.id: sample.text for sample in await profiles.list_samples(session, *owner)}
        await profiles.delete_sample(session, *owner, sample_id)
        title, text = "Deleted a text that showed how you write", kept[sample_id]
        target_id = sample_id
    await changes.tell(
        session,
        *owner,
        key=work.get_key(NAME, given),
        page="profile",
        target_id=target_id,
        title=title,
        text=text,
    )
    return f"{title}. They see a card for it."


async def _update_profile(work: Work, given: UpdateProfile) -> str:
    async with transaction() as session:
        if given.add_sample or given.delete_sample_id:
            return await _update_samples(session, work, given)
        wanted = given.model_dump(exclude_none=True)
        await changes.make(
            session,
            work.organization_id,
            work.user_id,
            key=work.get_key(NAME, given),
            page="profile",
            target_id=work.user_id,
            wanted=wanted,
            title="Changed your profile",
            text=list_changes(LABELS, wanted),
        )
    return "Changed. They see a card for it, with Undo."


UPDATE_PROFILE = AgentTool(
    name=NAME,
    description="""\
Change this person's own profile: their name, time zone, job, the words about them, the words \
they never use, whether you write posts for them by yourself, or the texts that show you how \
they write.

Use it when they ask for it, or tell you their job changed or a word they never want to see.
Not for how you should write or when they want to post, use remember.""",
    input=UpdateProfile,
    describe=lambda _: "Changing your profile",
    run=_update_profile,
)
