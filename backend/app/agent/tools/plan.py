from typing import Annotated, Self
from uuid import UUID

from pydantic import Field, model_validator

from app.agent.tools import AgentTool, Work
from app.agent.views import describe_day
from app.chat import service as chat
from app.database import AsyncSession, transaction
from app.errors import AppError
from app.posts import service as posts
from app.posts import service_drafts as drafts
from app.posts import service_planning as planning
from app.posts.schemas import MOST_UPDATES, Angle, DayReason, Topic
from app.schemas import Body, Day

NAME = "plan"


class Plan(Body):
    post_id: Annotated[
        UUID | None, Field(description="The post to move. Leave it out to book a new one")
    ] = None
    day: Annotated[Day, Field(description="The day it should go out, as YYYY-MM-DD")]
    reason: Annotated[
        DayReason,
        Field(
            description="Why this day, in one sentence the person can check. Leave it out only "
            "when they chose the day themselves"
        ),
    ] = ""
    topic: Annotated[
        Topic, Field(description="Only for a new post: what it is about, in three to eight words")
    ] = ""
    angle: Annotated[
        Angle,
        Field(description="Only for a new post: the one thing to tell of it, and whose moment"),
    ] = ""
    update_ids: list[UUID] = Field(
        default_factory=list,
        max_length=MOST_UPDATES,
        description="Only for a new post: the updates it tells of",
    )

    @model_validator(mode="after")
    def check_request(self) -> Self:
        if self.post_id is None and not self.topic:
            raise ValueError("Give the post_id, or the topic of a new post")
        if self.post_id is not None and (self.topic or self.angle or self.update_ids):
            raise ValueError("With a post_id, give only the day and the reason")
        return self


async def _check_woken(session: AsyncSession, work: Work, given: Plan) -> None:
    if not given.reason:
        raise AppError("NOT_ASKED", "Nobody chose this day, so say why it is the right one.", 422)
    if given.post_id is not None:
        opened = await posts.get(session, work.organization_id, work.user_id, given.post_id)
        if not planning.is_movable(opened.post):
            raise AppError(
                "NOT_ASKED",
                "They wrote in this post, chose its day themselves or have it for a launch, "
                "so it stays where it is.",
                403,
            )
        return
    if not given.update_ids:
        raise AppError("NOT_ASKED", "Give the updates it tells of. Without any, plan nothing.", 422)
    told = await planning.list_told(session, work.organization_id, given.update_ids)
    if told:
        ids = ", ".join(str(update_id) for update_id in told)
        raise AppError("ALREADY_TOLD", f"These are in a post already: {ids}. Leave them out.", 409)


async def _move(session: AsyncSession, work: Work, post_id: UUID, given: Plan) -> str:
    owner = work.organization_id, work.user_id
    before = (await posts.get(session, *owner, post_id)).post
    old_day, old_reason = before.day, before.day_reason
    if given.reason:
        moved = await planning.move(session, *owner, post_id, given.day, given.reason)
    else:
        moved = await posts.change(session, *owner, post_id, {"day": given.day})
    await chat.add_action(
        session,
        *owner,
        key=work.get_key(NAME, given),
        kind="post_moved",
        target_id=post_id,
        before={
            "topic": moved.post.topic,
            "day": old_day.isoformat() if old_day else None,
            "reason": old_reason,
        },
        after={"day": given.day.isoformat(), "reason": given.reason},
    )
    return f"Moved to {describe_day(given.day)}. They see a card for it."


async def _book(session: AsyncSession, work: Work, given: Plan) -> str:
    owner = work.organization_id, work.user_id
    opened = await posts.create(
        session,
        *owner,
        topic=given.topic,
        angle=given.angle,
        day=given.day,
        day_reason=given.reason,
        update_ids=given.update_ids,
    )
    await chat.add_action(
        session,
        *owner,
        key=work.get_key(NAME, given),
        kind="post_planned",
        target_id=opened.post.id,
        after={
            "topic": given.topic,
            "day": given.day.isoformat(),
            "reason": given.reason,
        },
    )
    if not given.update_ids:
        return f"Booked as post {opened.post.id}. Nothing is written yet."
    await drafts.start(session, *owner, opened.post.id)
    return (
        f"Booked as post {opened.post.id}. The draft is being written by itself and takes a "
        "minute or two. They see a card for it."
    )


async def _plan(work: Work, given: Plan) -> str:
    async with transaction() as session:
        if work.is_woken:
            await _check_woken(session, work, given)
        if given.post_id is None:
            return await _book(session, work, given)
        return await _move(session, work, given.post_id, given)


PLAN = AgentTool(
    name=NAME,
    description="""\
Book a new post of this person on a day, or move one of theirs to another day. A new one with \
updates is written right away by itself, so don't call write for it as well.

Use it when a day matters: they name one, ask when to post, or ask you to plan. Look up the \
updates first and give their ids.
Not for a post they want to read now without a day, use write.""",
    input=Plan,
    describe=lambda given: "Moving the post" if given.post_id else "Planning the post",
    run=_plan,
)
