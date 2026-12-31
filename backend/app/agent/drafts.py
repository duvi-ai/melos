from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from app.agent import checks, loop, readers
from app.agent.checks import Problem
from app.agent.context import join, write_organization, write_person
from app.agent.readers import Finding
from app.agent.service import Caller
from app.agent.texts import mark_material, read_prompt, read_skill
from app.agent.tools import Work
from app.agent.tools.look_up import LOOK_UP
from app.agent.tools.save_draft import Handed, offer_save_draft
from app.agent.views import describe_day, describe_update
from app.chat import service_actions as actions
from app.chat.models import AgentAction
from app.clients import model
from app.clients.model import FromPerson, Message, Purpose, Rules
from app.database import AsyncSession, transaction
from app.errors import AppError
from app.jobs import service as jobs
from app.posts import service as posts
from app.posts import service_drafts
from app.posts import service_versions as versions
from app.posts.service_versions import Seen
from app.profiles import service as profiles
from app.updates import service as updates
from app.users import service as users

RUN_SECONDS = 300
LAST_POSTS = 10
VOICE_SHARE = 4


@dataclass(frozen=True)
class Brief:
    messages: list[Message]
    author: str
    told: str
    voice: str
    based_on: Seen | None
    zone: ZoneInfo


class Unheard:
    async def do(self, doing: str) -> None: ...

    async def add(self, text: str) -> None: ...

    async def send_rest(self) -> None: ...


async def _get_action(session: AsyncSession, work: Work, post_id: UUID) -> AgentAction | None:
    return await actions.get_last(
        session, work.organization_id, work.user_id, kind="post_written", target_id=post_id
    )


async def _write_voice(session: AsyncSession, work: Work, *, most_tokens: int) -> str:
    owner = work.organization_id, work.user_id
    samples = await profiles.list_samples(session, *owner)
    posted = await versions.list_posted(session, *owner, limit=LAST_POSTS)
    parts = [f"They wrote this themselves:\n{sample.text}" for sample in samples]
    for text, drafted in posted:
        if drafted and drafted != text:
            parts.append(f"You wrote this:\n{drafted}\n\nThey changed it and posted this:\n{text}")
        else:
            parts.append(f"They posted this:\n{text}")
    kept: list[str] = []
    for part in parts:
        most_tokens -= model.estimate_tokens([FromPerson(part)], [])
        if most_tokens < 0:
            break
        kept.append(part)
    return "\n\n---\n\n".join(kept)


def _write_about(topic: str, day: date | None, today: date) -> str:
    return "\n".join(
        [
            f"It is {describe_day(today)}.",
            f"Topic: {topic or 'none given'}",
            f"It is planned for {describe_day(day)}." if day else "It has no day yet.",
        ]
    )


async def _build(
    session: AsyncSession, work: Work, post_id: UUID, *, answered: str | None, room: int
) -> Brief:
    opened = await posts.get(session, work.organization_id, work.user_id, post_id)
    person = await users.get_by_id(session, work.user_id)
    if person is None or opened.post.deleted_at is not None:
        raise AppError("POST_NOT_FOUND", "Post not found", 404)
    zone = ZoneInfo(person.time_zone)
    rows = await updates.list_by_ids(
        session, work.organization_id, [update.id for update in opened.updates]
    )
    action = await _get_action(session, work, post_id)
    request = (action.before or {}).get("request") if action else None
    voice = await _write_voice(session, work, most_tokens=room // VOICE_SHARE)
    told = join([f"They asked for this: {request}" if request else "", answered or ""])
    about = _write_about(opened.post.topic, opened.post.day, datetime.now(zone).date())
    before = opened.version.text if opened.version else ""
    known = join(
        [
            f"# Your guide\n\n{read_skill('writing')}",
            await write_organization(session, work),
            await write_person(session, work, person.name),
            mark_material("how they write", voice) if voice else "",
        ]
    )
    asked = join(
        [
            f"# The post to write\n\n{about}",
            told,
            mark_material(
                "the updates behind it",
                "\n".join(describe_update(row, zone) for row in rows)
                or "None yet. Look for them before you write.",
            ),
            mark_material("the text it has now, which yours replaces", before) if before else "",
            read_prompt("write_now"),
        ]
    )
    return Brief(
        [Rules(read_prompt("draft")), FromPerson(known, ends_reused=True), FromPerson(asked)],
        person.name,
        told,
        voice,
        versions.see(opened.version),
        zone,
    )


async def _list_facts(work: Work, brief: Brief, update_ids: list[UUID]) -> str:
    async with transaction() as session:
        rows = await updates.list_by_ids(session, work.organization_id, update_ids)
        person = await write_person(session, work, brief.author)
    return join([brief.told, "\n".join(describe_update(row, brief.zone) for row in rows), person])


def _write_fix(problems: list[Problem], findings: list[Finding]) -> FromPerson:
    lines = [
        *(f"- {problem.advice}" for problem in problems),
        *(f'- "{found.words}": {found.problem}' for found in findings),
    ]
    return FromPerson("\n".join([read_prompt("fix"), "", *lines]))


async def _finish(
    session: AsyncSession, work: Work, post_id: UUID, token: str, after: dict[str, str]
) -> None:
    action = await _get_action(session, work, post_id)
    if action is not None and action.undone_at is None:
        await actions.finish(session, work.organization_id, work.user_id, action.id, after)
    await jobs.require_finish(session, work.job_id, token)


async def _hand_in(work: Work, brief: Brief, room: int) -> tuple[Handed, list[Problem]]:
    handed = Handed()
    tools = [LOOK_UP, offer_save_draft(handed)]
    ending = loop.Ending("save_now", handed.is_done)

    async def run(messages: list[Message]) -> list[Message]:
        done = await loop.run(
            work,
            Purpose.DRAFT,
            messages,
            tools,
            Unheard(),
            room=room,
            seconds=RUN_SECONDS,
            ending=ending,
        )
        return done.sent

    async def check() -> list[Problem]:
        if handed.question:
            return []
        return await checks.check(
            work.organization_id, work.user_id, handed.text, handed.update_ids
        )

    sent = await run(brief.messages)
    if handed.question:
        return handed, []
    problems = await check()
    findings = await readers.read_fresh(
        Caller(work.organization_id, work.user_id),
        handed.text,
        author=brief.author,
        facts=await _list_facts(work, brief, handed.update_ids),
        voice=brief.voice,
    )
    if problems or findings:
        handed.clear()
        await run([*sent, _write_fix(problems, findings)])
        problems = await check()
    return handed, problems


async def write(work: Work, post_id: UUID, token: str, *, answered: str | None) -> None:
    owner = work.organization_id, work.user_id
    room = await model.read_room(Purpose.DRAFT)
    try:
        async with transaction() as session:
            brief = await _build(session, work, post_id, answered=answered, room=room)
        handed, problems = await _hand_in(work, brief, room)
        async with transaction() as session:
            if handed.text:
                question = problems[0].question if problems else None
                known = await updates.list_by_ids(session, work.organization_id, handed.update_ids)
                saved = await service_drafts.save(
                    session,
                    *owner,
                    post_id,
                    handed.text,
                    update_ids=[row[0].id for row in known],
                    based_on=brief.based_on,
                    question=question,
                )
                outcome = "asked" if question else "written"
                after = {
                    "outcome": outcome if saved.is_current else "kept_aside",
                    "version_id": str(saved.version.id),
                }
            else:
                is_open = await service_drafts.ask(
                    session, *owner, post_id, handed.question, based_on=brief.based_on
                )
                after = {"outcome": "asked" if is_open else "kept_aside"}
            await _finish(session, work, post_id, token, after)
    except AppError as error:
        if error.code != "POST_NOT_FOUND":
            raise


async def give_up(session: AsyncSession, work: Work, post_id: UUID) -> None:
    await service_drafts.give_up(session, work.organization_id, work.user_id, post_id)
    action = await _get_action(session, work, post_id)
    if action is not None and action.after is None:
        await actions.finish(
            session, work.organization_id, work.user_id, action.id, {"outcome": "failed"}
        )
