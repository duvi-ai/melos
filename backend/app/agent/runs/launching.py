from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date
from typing import Annotated
from uuid import UUID
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field

from app.agent import service as agent
from app.agent.page.context import join, write_organization
from app.agent.page.texts import mark_material, read_prompt, read_skill
from app.agent.page.views import describe_day, describe_launch, describe_update
from app.agent.service import Caller
from app.agent.tools import Work
from app.clients import model
from app.clients.model import FromModel, FromPerson, Message, Purpose, Rules, Usage
from app.database import AsyncSession, transaction
from app.errors import AppError
from app.jobs import service as jobs
from app.launches import service as launches
from app.launches import service_parts
from app.launches.service import OpenLaunch
from app.launches.service_parts import MOST_PARTS
from app.organizations import service as orgs
from app.search import service as search
from app.search.service import Question
from app.updates.service import UpdateFilters, UpdateRow

MOST_TOPIC = 80
MOST_ANGLE = 200
ALONE = 2


class Part(BaseModel):
    person: Annotated[int, Field(description="The number of the person")]
    topic: Annotated[str, Field(description="What the post is about, in three to eight words")]
    angle: Annotated[
        str, Field(description="What to tell of it and whose moment it is, in one sentence")
    ]
    day: Annotated[date, Field(description="One of the days this person is free")]
    update_ids: Annotated[list[UUID], Field(description="The updates of this person it tells of")]


class Parts(BaseModel):
    parts: Annotated[list[Part], Field(description="One for each person who has a story")]


@dataclass(frozen=True)
class Candidate:
    user_id: UUID
    name: str
    job_title: str
    free_days: list[date]
    rows: list[UpdateRow]


async def _list_candidates(
    session: AsyncSession, opened: OpenLaunch, question: Question
) -> list[Candidate]:
    launch = opened.launch
    found = await search.find(session, launch.organization_id, question, UpdateFilters())
    by_person: defaultdict[UUID, list[UpdateRow]] = defaultdict(list)
    for row in found:
        by_person[row[2].id].append(row)
    has_part = {author.id for _, author, _ in opened.posts}
    candidates: list[Candidate] = []
    for user_id, rows in by_person.items():
        if user_id in has_part or len(candidates) == MOST_PARTS - len(opened.posts):
            continue
        try:
            member = await orgs.get_member(session, launch.organization_id, user_id)
        except AppError:
            continue
        free = await service_parts.list_free_days(session, launch, user_id)
        if member.writes_posts and free:
            candidates.append(Candidate(user_id, rows[0][2].name, member.job_title, free, rows))
    return candidates


def _describe_candidate(number: int, candidate: Candidate, zone: ZoneInfo) -> str:
    return "\n".join(
        [
            f"Person {number}: {candidate.name}",
            *([f"Their job: {candidate.job_title}"] if candidate.job_title else []),
            f"Free on: {', '.join(describe_day(day) for day in candidate.free_days)}",
            *(describe_update(row, zone) for row in candidate.rows),
        ]
    )


async def _build(
    session: AsyncSession, work: Work, opened: OpenLaunch, candidates: list[Candidate]
) -> list[Message]:
    zone = await orgs.get_time_zone(session, work.organization_id)
    people = [
        _describe_candidate(number, candidate, zone)
        for number, candidate in enumerate(candidates, start=1)
    ]
    ask = (
        "Only one person is close to this launch. Give them two different parts on two different "
        "days if there are two stories in their updates, and one part if there is one."
        if len(candidates) == 1
        else "Give at most one part to each person."
    )
    return [
        Rules(read_prompt("angles")),
        FromPerson(
            join(
                [
                    f"# Your guide\n\n{read_skill('launches')}",
                    await write_organization(session, work),
                    mark_material("the launch", describe_launch(opened)),
                    mark_material("the people close to it", "\n\n".join(people)),
                    ask,
                ]
            )
        ),
    ]


def find_problems(parts: list[Part], candidates: list[Candidate], taken: set[str]) -> list[str]:
    problems: list[str] = []
    most = ALONE if len(candidates) == 1 else 1
    times = Counter(part.person for part in parts)
    topics = Counter(part.topic.strip().casefold() for part in parts)
    days = Counter((part.person, part.day) for part in parts)
    for part in parts:
        if not 1 <= part.person <= len(candidates):
            problems.append(f"There is no person {part.person}.")
            continue
        candidate = candidates[part.person - 1]
        topic = part.topic.strip()
        about = f'Person {part.person}, "{topic}":'
        own = {row[0].id for row in candidate.rows}
        if times[part.person] > most:
            problems.append(f"{about} this person has more than {most} part(s).")
        if not topic or len(topic) > MOST_TOPIC or not topic.isprintable():
            problems.append(f"{about} the topic has to be one line of 1 to {MOST_TOPIC} letters.")
        if len(part.angle) > MOST_ANGLE or not part.angle.isprintable():
            problems.append(f"{about} the angle has to be one line of {MOST_ANGLE} letters.")
        if topics[topic.casefold()] > 1 or topic.casefold() in taken:
            problems.append(f"{about} somebody else has the same topic.")
        if part.day not in candidate.free_days or days[part.person, part.day] > 1:
            problems.append(f"{about} {part.day.isoformat()} is not a free day of theirs.")
        if not part.update_ids or not set(part.update_ids) <= own:
            problems.append(f"{about} give ids of this person's own updates, at least one.")
    return problems


async def _choose(
    caller: Caller, messages: list[Message], candidates: list[Candidate], taken: set[str]
) -> list[Part]:
    answered = await agent.answer(caller, Purpose.PLAN, messages, Parts)
    problems = find_problems(answered.parts, candidates, taken)
    if problems:
        fix = "\n".join(["Correct this and give all the parts again:", *problems])
        again = [*messages, FromModel(answered.model_dump_json()), FromPerson(fix)]
        answered = await agent.answer(caller, Purpose.PLAN, again, Parts)
        problems = find_problems(answered.parts, candidates, taken)
    if problems:
        raise model.Unfit(f"The parts didn't fit, twice: {problems[0]}", Usage())
    return answered.parts


async def _save(
    session: AsyncSession,
    work: Work,
    launch_id: UUID,
    parts: list[Part],
    candidates: list[Candidate],
) -> None:
    launch = await launches.lock(session, work.organization_id, launch_id)
    opened = await launches.get(session, work.organization_id, launch_id)
    has_part = {author.id for _, author, _ in opened.posts}
    added: set[UUID] = set()
    for part in parts[: MOST_PARTS - len(opened.posts)]:
        user_id = candidates[part.person - 1].user_id
        if user_id in has_part:
            continue
        try:
            await service_parts.lock_writer(session, work.organization_id, user_id)
        except AppError:
            continue
        free = await service_parts.list_free_days(session, launch, user_id)
        day = part.day if part.day in free or not free else free[0]
        await service_parts.add_part(
            session,
            launch,
            user_id,
            day,
            by=work.user_id,
            topic=part.topic.strip(),
            angle=part.angle.strip(),
            update_ids=part.update_ids,
        )
        added.add(user_id)
    for user_id in added - {work.user_id}:
        await service_parts.tell_added(session, launch, user_id)


async def plan(work: Work, launch_id: UUID, token: str) -> None:
    try:
        async with transaction() as session:
            launch = (await launches.get(session, work.organization_id, launch_id)).launch
        asked = await search.read_question(f"{launch.name}\n{launch.facts}")
        async with transaction() as session:
            opened = await launches.get(session, work.organization_id, launch_id)
            candidates = await _list_candidates(
                session, opened, Question(launch.name, asked.vector)
            )
            messages = await _build(session, work, opened, candidates)
            await launches.tell_considered(
                session,
                work.organization_id,
                launch_id,
                work.job_id,
                token,
                [candidate.user_id for candidate in candidates],
            )
        taken = {post.topic.casefold() for post, _, _ in opened.posts}
        caller = Caller(work.organization_id, work.user_id)
        parts = await _choose(caller, messages, candidates, taken) if candidates else []
        async with transaction() as session:
            await _save(session, work, launch_id, parts, candidates)
            launches.tell(session, work.organization_id, launch_id)
            await jobs.require_finish(session, work.job_id, token)
    except AppError as error:
        if error.code != "LAUNCH_NOT_FOUND":
            raise
