from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from app.agent.page.texts import list_skills, mark_material, read_prompt, read_skill
from app.agent.page.views import describe_day, describe_open_post
from app.agent.tools import Work
from app.chat.models import AgentAction
from app.chat.models import Message as Said
from app.chat.schemas import Step
from app.chat.service import chat
from app.chat.service.chat import Turn
from app.clients import model
from app.clients.model import FromModel, FromPerson, FromTool, Message, Rules, ToolCall
from app.database import AsyncSession
from app.errors import AppError
from app.notes import service as notes
from app.organizations import service as orgs
from app.posts.service import posts
from app.users import service as users

MOST_CHAT_TOKENS = 200_000
CHAT_SHARE = 2
FREE_SHARE = 5
TURNS_AT_ONCE = 50
CALENDAR = timedelta(days=27)
UNASKED = "[Nobody wrote. What follows is what you told them by yourself.]"
OLDER_CHAT = (
    "This chat is longer than what you see here. Before you say they never told you something, "
    "look in the older part with look_up."
)


@dataclass(frozen=True)
class Page:
    messages: list[Message]
    chat_tokens: int
    has_left_out: bool


def read_chat_share(room: int) -> int:
    return min(MOST_CHAT_TOKENS, room // CHAT_SHARE)


def join(parts: Sequence[str]) -> str:
    return "\n\n".join(part for part in parts if part)


def _write_asked(asked: Sequence[Said], zone: ZoneInfo) -> str:
    return "\n\n".join(
        f"[{message.created_at.astimezone(zone):%Y-%m-%d %H:%M}] {message.text}"
        for message in asked
    )


def write_turn(turn: Turn, zone: ZoneInfo, *, words_only: bool = False) -> list[Message]:
    written: list[Message] = []
    if turn.asked:
        written.append(FromPerson(_write_asked(turn.asked, zone)))
    else:
        written.append(FromPerson(UNASKED))
    for number, saved in enumerate([] if words_only else turn.reply.steps):
        step = Step.model_validate(saved)
        calls = [
            ToolCall(f"{turn.reply.id.hex[-12:]}_{number}_{place}", call.name, call.arguments)
            for place, call in enumerate(step.calls)
        ]
        written.append(FromModel(step.text, calls))
        written += [
            FromTool(call.id, saved_call.result)
            for call, saved_call in zip(calls, step.calls, strict=True)
        ]
    return [*written, FromModel(turn.reply.text)]


async def write_organization(session: AsyncSession, work: Work) -> str:
    organization = await orgs.get_organization(session, work.organization_id)
    return join(
        [
            f"# The organization\n\n{organization.name}",
            f"Its rules for writing posts:\n{organization.writing_rules}"
            if organization.writing_rules
            else "",
            f"Private words, never in a post: {', '.join(organization.private_words)}"
            if organization.private_words
            else "",
        ]
    )


async def write_person(session: AsyncSession, work: Work, name: str) -> str:
    member = await orgs.get_member(session, work.organization_id, work.user_id)
    kept = await notes.list_notes(session, work.organization_id, work.user_id)
    return join(
        [
            f"# The person you work for\n\n{name}",
            f"Their job: {member.job_title}" if member.job_title else "",
            f"About them, in their words: {member.about}" if member.about else "",
            f"Words they never use: {', '.join(member.banned_words)}"
            if member.banned_words
            else "",
            "They turned off that you write posts for them by yourself."
            if not member.writes_posts
            else "",
            "\n".join(
                [
                    "Your notes about them:",
                    *(f"- {note.text} (note_id {note.id})" for note in reversed(kept)),
                ]
            )
            if kept
            else "You have no notes about them yet.",
        ]
    )


async def write_calendar(session: AsyncSession, work: Work, today: date) -> str:
    planned, _, _ = await posts.list_page(
        session,
        work.organization_id,
        posts.read_filters(work.user_id, first_day=today, last_day=today + CALENDAR),
        limit=posts.MOST_DAYS,
    )
    lines = [
        f"{describe_day(post.day)} | {author.name} | {post.state} | {post.topic or 'no topic yet'}"
        + (f" | theirs, id {post.id}" if author.id == work.user_id else "")
        for post, author, _ in planned
        if post.day
    ]
    return mark_material(
        "the calendar, the next four weeks", "\n".join(lines) or "Nothing is planned."
    )


async def _write_open_post(session: AsyncSession, work: Work, post_id: UUID | None) -> str:
    if post_id is None:
        return ""
    try:
        opened = await describe_open_post(session, work.organization_id, work.user_id, post_id)
    except AppError:
        return ""
    return join(
        [
            mark_material("the post open on their screen", opened),
            f"Your guide for this is open:\n\n{read_skill('editing')}",
        ]
    )


def write_done(done: Sequence[AgentAction]) -> str:
    if not done:
        return ""
    lines = [f"- {action.kind}: {action.after or action.before}" for action in done]
    return "\n".join(
        ["You started on this before and were cut off. You already did, so don't again:", *lines]
    )


async def _read_chat(
    session: AsyncSession, work: Work, zone: ZoneInfo, *, after: UUID | None, share: int
) -> tuple[list[Message], int, bool]:
    fitting: list[list[Message]] = []
    tokens = 0
    before: UUID | None = None
    while turns := await chat.list_turns(
        session,
        work.organization_id,
        work.user_id,
        after=after,
        before=before,
        limit=TURNS_AT_ONCE,
    ):
        for turn in turns:
            written = write_turn(turn, zone)
            size = model.estimate_tokens(written, [])
            if tokens + size > share:
                words = write_turn(turn, zone, words_only=True)
                size = model.estimate_tokens(words, [])
                if tokens + size <= share:
                    fitting.append(words)
                    tokens += size
                return [part for turn in reversed(fitting) for part in turn], tokens, True
            fitting.append(written)
            tokens += size
        before = turns[-1].reply.id
    return [part for turn in reversed(fitting) for part in turn], tokens, False


def _mark_reused(messages: list[Message]) -> list[Message]:
    last = max(place for place, said in enumerate(messages) if isinstance(said, FromPerson))
    marked = FromPerson(messages[last].text, ends_reused=True)
    return [*messages[:last], marked, *messages[last + 1 :]]


async def build(
    session: AsyncSession, work: Work, waiting: Sequence[Said], *, room: int, tools_tokens: int
) -> Page:
    person = await users.get_by_id(session, work.user_id)
    if person is None:
        raise AppError("MEMBER_NOT_FOUND", "Member not found", 404)
    zone = ZoneInfo(person.time_zone)
    now = datetime.now(UTC).astimezone(zone)
    summary, summary_until = await orgs.get_chat_summary(
        session, work.organization_id, work.user_id
    )
    done = await chat.list_actions_of_run(session, work.organization_id, work.user_id, work.run)

    rules = Rules(read_prompt("rules"))
    known = FromPerson(
        join(
            [
                f"# Your guides, to open with open_skill\n\n{list_skills()}",
                await write_organization(session, work),
                await write_person(session, work, person.name),
                mark_material("your memory of the older part of this chat", summary)
                if summary
                else "",
            ]
        )
    )
    today = FromPerson(
        join(
            [
                f"It is {describe_day(now.date())}, {now:%H:%M} in {person.time_zone}.",
                await write_calendar(session, work, now.date()),
                await _write_open_post(session, work, waiting[-1].post_id),
                write_done(done),
                f"# What they write now\n\n{_write_asked(waiting, zone)}",
            ]
        )
    )

    around = model.estimate_tokens([rules, known, today], []) + tools_tokens
    share = min(read_chat_share(room), max(0, room - around - room // FREE_SHARE))
    said, tokens, has_left_out = await _read_chat(
        session, work, zone, after=summary_until, share=share
    )
    if has_left_out:
        today = FromPerson(join([OLDER_CHAT, today.text]))
    return Page([rules, *_mark_reused([known, *said]), today], tokens, has_left_out)
