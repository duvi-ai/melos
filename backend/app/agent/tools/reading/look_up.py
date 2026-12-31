from datetime import UTC, date, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from pydantic import Field

from app.agent.page.views import describe_day, describe_launch, describe_open_post
from app.agent.tools import AgentTool, Work
from app.agent.tools.people import find_person
from app.chat.service import chat
from app.database import AsyncSession, transaction
from app.launches import service as launches
from app.organizations import service as orgs
from app.posts.service import posts
from app.profiles import service as profiles
from app.schemas import Body, Day, Text
from app.search import service as search
from app.search.service import MOST_FOUND, Question
from app.updates import service as updates
from app.users import service as users

MOST_CHAT_CHARACTERS = 1000
SEARCHED = {"updates", "posts", "chat"}
LONGEST_RANGE = timedelta(days=posts.MOST_DAYS - 1)
DOING = {
    "updates": "Looking through updates",
    "posts": "Looking through posts",
    "chat": "Looking through this chat",
    "launches": "Looking through launches",
    "people": "Looking at who is here",
    "samples": "Reading how they write",
}


class LookUp(Body):
    what: Annotated[
        Literal["updates", "posts", "chat", "launches", "people", "samples"],
        Field(
            description="updates: what people finished. posts: drafts, planned and posted ones. "
            "chat: older messages between you and this person. launches: all of them, with who "
            "tells what. people: everyone here with their role, team and job, and the teams. "
            "samples: the texts of theirs that show you how they write"
        ),
    ]
    query: Annotated[
        Text,
        Field(
            max_length=160,
            description="Only for updates, posts, chat and people. One to three words the text "
            "itself would use, not the whole question",
        ),
    ] = ""
    person: Annotated[
        Text,
        Field(
            max_length=80,
            description="Whose, if they asked about one person. A name, or me for the person you "
            "work for. Leave it out to look through everyone's",
        ),
    ] = ""
    feature: Annotated[
        Text, Field(max_length=60, description="Only for updates. The exact name of a feature")
    ] = ""
    since: Annotated[Day | None, Field(description="The first day, as YYYY-MM-DD")] = None
    until: Annotated[Day | None, Field(description="The last day, as YYYY-MM-DD")] = None
    state: Annotated[
        Literal["planned", "question", "ready", "posted", "deleted"] | None,
        Field(
            description="Only for posts. ready means written and not posted yet. deleted shows "
            "only their own"
        ),
    ] = None
    post_id: Annotated[
        UUID | None, Field(description="Only for posts. Reads this one whole, with its comments")
    ] = None


async def _read_person(session: AsyncSession, work: Work, name: str) -> list[UUID] | None:
    return [(await find_person(session, work, name)).id] if name else None


async def _look_up_updates(
    session: AsyncSession, work: Work, given: LookUp, question: Question | None, zone: ZoneInfo
) -> list[str]:
    filters = await updates.read_filters(
        session,
        work.organization_id,
        feature=given.feature,
        user_ids=await _read_person(session, work, given.person),
        from_day=given.since,
        to_day=given.until,
    )
    found, _, _ = await search.list_page(
        session, work.organization_id, question, filters, limit=MOST_FOUND
    )
    used = await posts.list_using(
        session, work.organization_id, [update.id for update, _, _ in found]
    )
    return [
        f"{describe_day(update.created_at.astimezone(zone).date())} | {sender.name}"
        f" | {feature.name}: {update.headline} {update.detail}".rstrip()
        + (" | already in a post" if used[update.id] else "")
        + f" | id {update.id}"
        for update, feature, sender in found
    ]


def _read_range(since: date | None, until: date | None) -> tuple[date | None, date | None]:
    if since and until is None:
        return since, since + LONGEST_RANGE
    if until and since is None:
        return until - LONGEST_RANGE, until
    return since, until


async def _look_up_posts(
    session: AsyncSession, work: Work, given: LookUp, question: Question | None
) -> list[str]:
    first_day, last_day = _read_range(given.since, given.until)
    filters = posts.read_filters(
        work.user_id,
        user_ids=await _read_person(session, work, given.person),
        state=given.state,
        first_day=first_day,
        last_day=last_day,
    )
    found, _, _ = await search.list_posts(
        session, work.organization_id, question, filters, limit=MOST_FOUND
    )
    return [
        f"{describe_day(post.day) if post.day else 'no day'} | {author.name} | {post.state}"
        f" | {post.topic or 'no topic yet'} | id {post.id}"
        for post, author, _ in found[:MOST_FOUND]
    ]


async def _look_up_chat(
    session: AsyncSession, work: Work, given: LookUp, question: Question | None, zone: ZoneInfo
) -> list[str]:
    filters = await chat.read_filters(
        session,
        work.organization_id,
        work.user_id,
        from_day=given.since,
        to_day=given.until,
    )
    return [
        f"{describe_day(message.created_at.astimezone(zone).date())}"
        f" | {'they' if message.role == 'person' else 'you'} said:"
        f" {message.text[:MOST_CHAT_CHARACTERS]}"
        for message in await search.list_messages(session, work.organization_id, question, filters)
    ]


def _explain_nothing(given: LookUp, today: str) -> str:
    if given.what not in SEARCHED:
        return f"There are none, looked up on {today}."
    limits = [
        name for name in ("person", "feature", "since", "until", "state") if getattr(given, name)
    ]
    ways = [
        *(["with one other word", "without a query, to see the newest"] if given.query else []),
        *([f"without {' and '.join(limits)}"] if limits else []),
    ]
    advice = f" This doesn't mean there is nothing. Try again {', or '.join(ways)}." if ways else ""
    return f"Nothing found, looked up on {today}.{advice}"


async def _look_up_launches(session: AsyncSession, work: Work) -> list[str]:
    found, _, _ = await launches.list_page(
        session, work.organization_id, offset_id=None, limit=MOST_FOUND
    )
    return [
        "\n".join(
            [
                f"id {opened.launch.id}",
                describe_launch(opened),
                *(
                    f"In it: {author.name}, {describe_day(post.day) if post.day else 'no day'}, "
                    f"{post.state}"
                    for post, author, _ in opened.posts
                ),
            ]
        )
        for opened in found
    ]


async def _look_up_people(session: AsyncSession, work: Work, given: LookUp) -> list[str]:
    teams = {team.id: team.name for team, _ in await orgs.list_teams(session, work.organization_id)}
    found, _, _ = await orgs.list_members(
        session,
        work.organization_id,
        query=given.person or given.query or None,
        team_id=None,
        offset_id=None,
        limit=MOST_FOUND,
    )
    return [
        f"{user.name} | {member.role} | {member.job_title or 'no job given'} | "
        f"{teams[member.team_id] if member.team_id else 'no team'} | {user.email}"
        for member, user in found
    ] + ([f"The teams: {', '.join(teams.values())}"] if teams else [])


async def _look_up_samples(session: AsyncSession, work: Work) -> list[str]:
    kept = await profiles.list_samples(session, work.organization_id, work.user_id)
    return [f"id {sample.id}\n{sample.text}" for sample in kept]


async def _look_up(work: Work, given: LookUp) -> str:
    question = await search.read_question(given.query) if given.query else None
    async with transaction() as session:
        person = await users.get_by_id(session, work.user_id)
        zone = ZoneInfo(person.time_zone) if person else ZoneInfo("UTC")
        if given.post_id is not None:
            return await describe_open_post(
                session, work.organization_id, work.user_id, given.post_id
            )
        match given.what:
            case "updates":
                lines = await _look_up_updates(session, work, given, question, zone)
            case "posts":
                lines = await _look_up_posts(session, work, given, question)
            case "chat":
                lines = await _look_up_chat(session, work, given, question, zone)
            case "launches":
                lines = await _look_up_launches(session, work)
            case "people":
                lines = await _look_up_people(session, work, given)
            case "samples":
                lines = await _look_up_samples(session, work)
    today = describe_day(datetime.now(UTC).astimezone(zone).date())
    if not lines:
        return _explain_nothing(given, today)
    more = " There may be more." if len(lines) == MOST_FOUND else ""
    return "\n".join([f"{len(lines)} found, looked up on {today}.{more}", *lines])


LOOK_UP = AgentTool(
    name="look_up",
    description="""\
Find updates, posts, launches, people, or something said earlier in this chat. At most 20 at a \
time: with a query the best first, without one the newest first.

Use it before you say what someone did, wrote or planned, and before you say that something \
isn't there. For a question about a time, such as last week, give since and until and no query.""",
    input=LookUp,
    describe=lambda given: DOING[given.what],
    run=_look_up,
    is_material=True,
)
