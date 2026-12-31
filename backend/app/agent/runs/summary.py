import json
from contextlib import aclosing
from uuid import UUID
from zoneinfo import ZoneInfo

from app.agent import service as agent
from app.agent.page.context import TURNS_AT_ONCE, read_chat_share, write_turn
from app.agent.page.texts import mark_material, read_prompt
from app.agent.service import Caller
from app.chat.service import chat
from app.chat.service.chat import Turn
from app.clients import model
from app.clients.model import FromModel, FromPerson, FromTool, Message, Purpose, Reply, Rules, Usage
from app.database import AsyncSession, transaction
from app.jobs import service as jobs
from app.organizations import service as orgs
from app.users import service as users

SUMMARIZE_KIND = "agent.summarize"
KEPT_SHARE = 4
FREE_SHARE = 5
MOST_SUMMARY_TOKENS = 12_000
TOKENS_PER_WORD = 2
MOST_RESULT_CHARACTERS = 2_000
TOO_LONG = "The summary was too long, twice"


async def ask(session: AsyncSession, organization_id: UUID, user_id: UUID) -> None:
    key = f"summary:{organization_id}:{user_id}"
    await jobs.add(
        session,
        SUMMARIZE_KIND,
        organization_id=organization_id,
        user_id=user_id,
        lock_key=key,
        once_key=key,
    )


def _write_message(message: Message) -> str:
    match message:
        case FromPerson(text):
            return f"The person: {text}"
        case FromTool(_, text):
            return f"Found: {text[:MOST_RESULT_CHARACTERS]}"
        case FromModel(text, calls):
            looked_up = [f"Melos used {call.name}: {json.dumps(call.arguments)}" for call in calls]
            return "\n".join([*([f"Melos: {text}"] if text else []), *looked_up])
        case Rules(text):
            return text


def _write_turn(turn: Turn, zone: ZoneInfo, *, words_only: bool = False) -> str:
    return "\n".join(
        _write_message(message) for message in write_turn(turn, zone, words_only=words_only)
    )


def _count(text: str) -> int:
    return model.estimate_tokens([FromPerson(text)], [])


async def _list_older(
    session: AsyncSession, organization_id: UUID, user_id: UUID, *, after: UUID | None, keep: int
) -> list[Turn]:
    older: list[Turn] = []
    kept = 0
    before: UUID | None = None
    while turns := await chat.list_turns(
        session, organization_id, user_id, after=after, before=before, limit=TURNS_AT_ONCE
    ):
        for turn in turns:
            kept += model.estimate_tokens(write_turn(turn, ZoneInfo("UTC")), [])
            if kept > keep:
                older.append(turn)
        before = turns[-1].reply.id
    return older[::-1]


def _cut_piece(turns: list[Turn], zone: ZoneInfo, most_tokens: int) -> tuple[str, list[Turn]]:
    written: list[str] = []
    left = most_tokens
    for turn in turns:
        text = _write_turn(turn, zone)
        if _count(text) > most_tokens:
            text = _write_turn(turn, zone, words_only=True)
        left -= _count(text)
        if left < 0 and written:
            break
        written.append(text)
    return "\n\n".join(written), turns[len(written) :]


async def _write(caller: Caller, messages: list[Message]) -> str:
    text = ""
    async with aclosing(agent.stream(caller, Purpose.SUMMARY, messages, [])) as parts:
        async for part in parts:
            if isinstance(part, Reply):
                text = part.message.text.strip()
    return text


async def _fold(caller: Caller, so_far: str, piece: str, most_tokens: int) -> str:
    messages: list[Message] = [
        Rules(read_prompt("summary")),
        FromPerson(
            "\n\n".join(
                [
                    mark_material("the memory so far", so_far or "Nothing yet."),
                    mark_material("the chat that comes after it", piece),
                    f"Write the new memory now, in {most_tokens // TOKENS_PER_WORD} words at most.",
                ]
            )
        ),
    ]
    written = await _write(caller, messages)
    if _count(written) <= most_tokens:
        return written
    messages += [
        FromModel(written),
        FromPerson(
            "That is too long. Write it again with half the words. "
            "Cut what was looked up before you cut anything the person said."
        ),
    ]
    written = await _write(caller, messages)
    if _count(written) > most_tokens:
        raise model.Unfit(TOO_LONG, Usage())
    return written


async def fold_older(organization_id: UUID, user_id: UUID) -> None:
    share = read_chat_share(await model.read_room(Purpose.CHAT))
    room = await model.read_room(Purpose.SUMMARY)
    most_tokens = min(MOST_SUMMARY_TOKENS, share // KEPT_SHARE)
    async with transaction() as session:
        person = await users.get_by_id(session, user_id)
        summary, until = await orgs.get_chat_summary(session, organization_id, user_id)
        older = await _list_older(
            session, organization_id, user_id, after=until, keep=share // KEPT_SHARE
        )
    zone = ZoneInfo(person.time_zone) if person else ZoneInfo("UTC")
    caller = Caller(organization_id, user_id)

    while older:
        around = _count(read_prompt("summary")) + _count(summary) + most_tokens
        piece, rest = _cut_piece(older, zone, room - around - room // FREE_SHARE)
        summary = await _fold(caller, summary, piece, most_tokens)
        last = older[len(older) - len(rest) - 1].reply.id
        async with transaction() as session:
            if not await orgs.save_chat_summary(
                session, organization_id, user_id, summary=summary, until=last, replaces=until
            ):
                return
        until, older = last, rest
