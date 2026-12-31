from dataclasses import dataclass, replace
from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from app.agent import loop
from app.agent import service as agent
from app.agent.page.context import (
    join,
    write_calendar,
    write_done,
    write_organization,
    write_person,
)
from app.agent.page.texts import mark_material, read_prompt, read_skill
from app.agent.page.views import describe_day, describe_post, describe_threads, list_open_threads
from app.agent.tools import Result, Unheard, Work
from app.agent.tools.endings.answer import Answered, offer_answer
from app.agent.tools.person.remember import REMEMBER
from app.agent.tools.posts.edit import EDIT, Edit
from app.agent.tools.posts.plan import PLAN
from app.agent.tools.posts.write import WRITE
from app.agent.tools.reading.look_up import LOOK_UP, LookUp
from app.agent.tools.reading.read_pages import READ_PAGES
from app.chat.models import AgentAction
from app.chat.service import chat
from app.clients import model
from app.clients.model import FromPerson, Message, Purpose, Rules
from app.comments import service_requests as requests
from app.comments.models import Comment
from app.database import AsyncSession, transaction
from app.errors import AppError
from app.jobs import service as jobs
from app.posts.service import versions
from app.users import service as users

RUN_SECONDS = 120
PRIVATE = {"chat", "samples"}
CUT_OFF = "I was cut off after this change: {summary}. Look at the post before you go on."
BLOCKED = (
    "I can't do this, because the AI model isn't working. An admin can see why in Settings. "
    "Write @melos again once it is back."
)
FAILED = "I couldn't do this. Write @melos again to try once more."


@dataclass(frozen=True)
class Asked:
    comment: Comment
    messages: list[Message]
    others: set[UUID]


async def _get_change(session: AsyncSession, work: Work, post_id: UUID) -> AgentAction | None:
    done = await chat.list_actions_of_run(session, work.organization_id, work.user_id, work.run)
    changes = [
        action for action in done if action.kind == "post_changed" and action.target_id == post_id
    ]
    return changes[-1] if changes else None


async def _edit_once(work: Work, given: Edit) -> str | Result:
    async with transaction() as session:
        change = await _get_change(session, work, given.post_id)
    if change is not None:
        raise AppError(
            "ALREADY_DONE",
            "You already changed the post for this comment, and one Undo has to take all of it "
            "back. Say in your answer what is left.",
            409,
        )
    return await EDIT.run(work, given)


async def _look_up_shared(work: Work, given: LookUp) -> str | Result:
    if given.what in PRIVATE:
        raise AppError("FORBIDDEN", "This is private, and everyone reads your answer here.", 403)
    return await LOOK_UP.run(work, given)


TOOLS = [
    replace(LOOK_UP, run=_look_up_shared),
    REMEMBER,
    PLAN,
    WRITE,
    replace(EDIT, run=_edit_once),
]


async def _build(session: AsyncSession, work: Work, comment: Comment) -> Asked:
    owner = work.organization_id, work.user_id
    person = await users.get_by_id(session, work.user_id)
    if person is None:
        raise AppError("MEMBER_NOT_FOUND", "Member not found", 404)
    now = datetime.now(ZoneInfo(person.time_zone))
    asked_in = comment.parent_id or comment.id
    threads = await list_open_threads(session, *owner, comment.post_id)
    done = await chat.list_actions_of_run(session, *owner, work.run)
    known = join(
        [
            f"# Your guide\n\n{read_skill('editing')}",
            await write_organization(session, work),
            await write_person(session, work, person.name),
        ]
    )
    today = join(
        [
            f"It is {describe_day(now.date())}, {now:%H:%M}.",
            await write_calendar(session, work, now.date()),
            mark_material("the post", await describe_post(session, *owner, comment.post_id)),
            mark_material("the open comments", "\n".join(describe_threads(threads, with_ids=True))),
            write_done(done),
            f"# What they ask\n\nUnder comment {asked_in}, {person.name} wrote:\n\n{comment.text}",
        ]
    )
    return Asked(
        comment,
        [
            Rules(read_prompt("comment")),
            FromPerson(known, ends_reused=True),
            FromPerson(today),
        ],
        {thread.first.comment.id for thread in threads} - {asked_in},
    )


async def _get_version_number(session: AsyncSession, work: Work, change: AgentAction) -> int | None:
    return await versions.get_number(
        session, work.organization_id, change.target_id, UUID((change.after or {})["version_id"])
    )


async def answer(work: Work, comment_id: UUID, token: str) -> None:
    owner = work.organization_id, work.user_id
    async with transaction() as session:
        comment = await requests.start(session, *owner, comment_id)
    if comment is None:
        return
    async with transaction() as session:
        asked = await _build(session, work, comment)

    tools = [*TOOLS, READ_PAGES] if model.can_read_web() else TOOLS
    answered = Answered()
    await loop.run(
        work,
        Purpose.CHAT,
        asked.messages,
        [*tools, offer_answer(answered, others=asked.others)],
        Unheard(),
        room=await model.read_room(Purpose.CHAT),
        seconds=RUN_SECONDS,
        ending=loop.Ending("answer_comment", answered.is_done),
    )
    async with transaction() as session:
        change = await _get_change(session, work, comment.post_id)
        await requests.answer(
            session,
            *owner,
            comment_id,
            state="question" if answered.is_question else "changed" if change else "answered",
            text=answered.text,
            version_number=await _get_version_number(session, work, change) if change else None,
            others=answered.others,
        )
        await jobs.require_finish(session, work.job_id, token)


async def give_up(session: AsyncSession, work: Work, comment_id: UUID) -> None:
    owner = work.organization_id, work.user_id
    comment = await requests.get(session, *owner, comment_id)
    if comment is None:
        return
    change = await _get_change(session, work, comment.post_id)
    if change is not None:
        summary = (change.after or {})["summary"]
        await requests.answer(
            session,
            *owner,
            comment_id,
            state="changed",
            text=CUT_OFF.format(summary=summary),
            version_number=await _get_version_number(session, work, change),
        )
        return
    is_blocked = await agent.is_blocked(session, work.organization_id)
    await requests.answer(
        session, *owner, comment_id, state="failed", text=BLOCKED if is_blocked else FAILED
    )
