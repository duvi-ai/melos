from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from app.agent import loop
from app.agent.context import join, write_calendar, write_organization, write_person
from app.agent.texts import mark_material, read_prompt, read_skill
from app.agent.tools import WOKEN, Unheard, Work
from app.agent.tools.finish import Finished, offer_finish
from app.agent.tools.look_up import LOOK_UP
from app.agent.tools.plan import PLAN
from app.agent.tools.write import start_draft
from app.agent.views import describe_day, describe_open_post, describe_update
from app.chat import service as chat
from app.chat.models import AgentAction
from app.chat.models import Message as Said
from app.clients import model
from app.clients.model import FromPerson, Message, Purpose, Rules
from app.database import AsyncSession, transaction
from app.jobs import service as jobs
from app.jobs.registry import Due
from app.organizations import service as orgs
from app.posts import service as posts
from app.posts import service_planning as planning
from app.updates import service as updates
from app.users import service as users

RUN_SECONDS = 180
LAST_SAID = 5
AHEAD = timedelta(days=13)
LATE_AT_MOST = timedelta(hours=12)
MORNING = time(8)
WEEKLY = time(9)
STARTED = "wasn't written yet, so you just started the draft. It is there in a minute or two"
NOT_READY = (
    "It is morning, and these posts are due but not ready. Everything there is to know about them "
    "is here, so tell the person in one or two sentences, and finish:"
)

type FindReason = Callable[[AsyncSession, Work, date], Awaitable[str | None]]


@dataclass(frozen=True)
class State:
    reason: str
    zone: ZoneInfo
    name: str
    unsaid: Sequence[AgentAction]
    said: Sequence[Said]
    may_tell: bool


def get_lock_key(organization_id: UUID, user_id: UUID) -> str:
    return f"wake:{organization_id}:{user_id}"


async def _list_unsaid(session: AsyncSession, work: Work) -> list[AgentAction]:
    return await chat.list_actions_of_run(session, work.organization_id, work.user_id, WOKEN)


async def find_new_work(session: AsyncSession, work: Work, _: date) -> str | None:
    if not await planning.list_untold(session, work.organization_id, work.user_id):
        return None
    return "They finished something. Is there a post in what isn't in one yet?"


async def find_morning(session: AsyncSession, work: Work, today: date) -> str | None:
    filters = posts.read_filters(
        work.user_id,
        user_ids=[work.user_id],
        first_day=today,
        last_day=today + timedelta(days=1),
    )
    rows, _, _ = await posts.list_page(
        session, work.organization_id, filters, limit=posts.MOST_DAYS
    )
    late = [row[0] for row in rows if row[0].state in {"planned", "question"}]
    writing = await posts.list_writing(session, work.organization_id, [post.id for post in late])
    lines: list[str] = []
    for post in late:
        if post.id in writing:
            continue
        if post.state == "planned":
            opened = await posts.get(session, work.organization_id, work.user_id, post.id)
            await start_draft(session, work, opened, key=f"{work.run}{post.id}")
        done = f"waits for their answer to: {post.question}" if post.question else STARTED
        when = "today" if post.day == today else "tomorrow"
        lines.append(f"- {post.topic or 'no topic yet'}, due {when}: {done}")
    if lines:
        return "\n".join([NOT_READY, *lines])
    if await _list_unsaid(session, work):
        return "It is morning. You haven't told them yet what you did."
    return None


async def find_weekly(session: AsyncSession, work: Work, today: date) -> str | None:
    filters = posts.read_filters(
        work.user_id, user_ids=[work.user_id], first_day=today, last_day=today + AHEAD
    )
    rows, _, _ = await posts.list_page(
        session, work.organization_id, filters, limit=posts.MOST_DAYS
    )
    has_work = await planning.list_untold(session, work.organization_id, work.user_id)
    if not has_work and not any(planning.is_movable(row[0]) for row in rows):
        return None
    return "A new week. Look at the next two weeks: does the plan still hold, and is one missing?"


def find_nearby(post_id: UUID, other_id: UUID) -> FindReason:
    async def find(session: AsyncSession, work: Work, _: date) -> str | None:
        owner = work.organization_id, work.user_id
        if not await planning.is_still_near(session, work.organization_id, post_id, other_id):
            return None
        own = await describe_open_post(session, *owner, post_id)
        other = await describe_open_post(session, *owner, other_id)
        return join(
            [
                "A teammate has a post about the same feature within two days of theirs. People "
                "follow both, and to them it is the same news twice. Move theirs to the next good "
                "day that is three days away or more, earlier or later.",
                mark_material("their post", own),
                mark_material("the teammate's post", other),
            ]
        )

    return find


async def _read_state(session: AsyncSession, work: Work, find: FindReason) -> State | None:
    owner = work.organization_id, work.user_id
    member = await orgs.get_member(session, *owner)
    person = await users.get_by_id(session, work.user_id)
    if person is None or not member.writes_posts:
        return None
    zone = ZoneInfo(person.time_zone)
    today = datetime.now(zone).date()
    reason = await find(session, work, today)
    if reason is None:
        return None
    said = await chat.list_unasked(session, *owner, limit=LAST_SAID)
    return State(
        reason=reason,
        zone=zone,
        name=person.name,
        unsaid=await _list_unsaid(session, work),
        said=said,
        may_tell=not said or said[0].created_at.astimezone(zone).date() < today,
    )


async def _write_work(session: AsyncSession, work: Work, zone: ZoneInfo) -> str:
    owner = work.organization_id, work.user_id
    rows = await updates.list_by_ids(
        session, work.organization_id, await planning.list_untold(session, *owner)
    )
    return mark_material(
        "what they finished in the last two weeks that is in no post",
        "\n".join(describe_update(row, zone) for row in rows) or "Nothing.",
    )


async def _write_pace(session: AsyncSession, work: Work, zone: ZoneInfo) -> str:
    pace = await planning.read_pace(session, work.organization_id, work.user_id)
    posted = (
        f"They last posted on {describe_day(pace.last_posted_at.astimezone(zone).date())}."
        if pace.last_posted_at
        else "They haven't posted anything yet."
    )
    return f"Written posts whose day went by unused: {pace.unused}. {posted}"


def _write_said(state: State) -> str:
    said = "\n".join(
        f"[{message.created_at.astimezone(state.zone):%Y-%m-%d}] {message.text}"
        for message in reversed(state.said)
    )
    unsaid = "\n".join(
        f"- {action.kind}, post_id {action.target_id}: {action.after}" for action in state.unsaid
    )
    return join(
        [
            f"What you last told them by yourself:\n{said}" if said else "",
            f"What you already did and haven't told them. Don't do it again:\n{unsaid}"
            if unsaid
            else "",
            "You may tell them something today."
            if state.may_tell
            else "You already told them something today. Do what needs doing and finish without a "
            "message. They hear of it tomorrow.",
        ]
    )


async def _build(session: AsyncSession, work: Work, state: State) -> list[Message]:
    now = datetime.now(state.zone)
    known = join(
        [
            f"# Your guide\n\n{read_skill('planning')}",
            await write_organization(session, work),
            await write_person(session, work, state.name),
        ]
    )
    today = join(
        [
            f"It is {describe_day(now.date())}, {now:%H:%M}.",
            await write_calendar(session, work, now.date()),
            await _write_work(session, work, state.zone),
            await _write_pace(session, work, state.zone),
            _write_said(state),
            f"# Why you woke up\n\n{state.reason}",
        ]
    )
    return [
        Rules(read_prompt("wake")),
        FromPerson(known, ends_reused=True),
        FromPerson(today),
    ]


async def wake(work: Work, token: str, find: FindReason) -> None:
    async with transaction() as session:
        state = await _read_state(session, work, find)
        if state is None:
            return
        messages = await _build(session, work, state)

    finished = Finished()

    async def must_tell() -> bool:
        async with transaction() as session:
            return state.may_tell and bool(await _list_unsaid(session, work))

    await loop.run(
        work,
        Purpose.PLAN,
        messages,
        [LOOK_UP, PLAN, offer_finish(finished, must_tell=must_tell)],
        Unheard(),
        room=await model.read_room(Purpose.PLAN),
        seconds=RUN_SECONDS,
        ending=loop.Ending("finish_now", lambda: finished.is_done),
    )
    async with transaction() as session:
        if finished.message and state.may_tell:
            await chat.save_unasked(
                session, work.organization_id, work.user_id, text=finished.message, run=WOKEN
            )
        await jobs.require_finish(session, work.job_id, token)


async def add_nearby(session: AsyncSession, organization_id: UUID, post_id: UUID) -> None:
    for post, other in await planning.list_to_move(session, organization_id, post_id):
        pair = ":".join(sorted((str(post.id), str(other.id))))
        await jobs.add(
            session,
            "agent.nearby",
            organization_id=organization_id,
            user_id=post.user_id,
            payload={"post_id": str(post.id), "other_id": str(other.id)},
            lock_key=get_lock_key(organization_id, post.user_id),
            once_key=f"nearby:{pair}",
        )


async def _find_due(
    session: AsyncSession, name: str, at: time, *, weekday: int | None
) -> list[Due]:
    now = datetime.now(UTC)
    due: list[Due] = []
    for organization_id, user_id, time_zone in await orgs.list_writers(session):
        local = now.astimezone(ZoneInfo(time_zone))
        planned = datetime.combine(local.date(), at, local.tzinfo).astimezone(UTC)
        if planned <= now < planned + LATE_AT_MOST and weekday in {None, local.weekday()}:
            due.append(
                Due(
                    organization_id,
                    user_id,
                    get_lock_key(organization_id, user_id),
                    f"{name}:{organization_id}:{user_id}:{local.date().isoformat()}",
                )
            )
    return due


async def find_mornings_due(session: AsyncSession) -> list[Due]:
    return await _find_due(session, "morning", MORNING, weekday=None)


async def find_weeks_due(session: AsyncSession) -> list[Due]:
    return await _find_due(session, "weekly", WEEKLY, weekday=0)
