from collections.abc import Sequence
from uuid import UUID

from app.agent import context, loop, summary
from app.agent.tools import Work
from app.agent.tools.add_launch import ADD_LAUNCH
from app.agent.tools.edit import EDIT
from app.agent.tools.look_up import LOOK_UP
from app.agent.tools.open_skill import OPEN_SKILL
from app.agent.tools.plan import PLAN
from app.agent.tools.remember import REMEMBER
from app.agent.tools.write import WRITE
from app.chat import service as chat
from app.chat.models import Message
from app.chat.service_writing import Writing
from app.clients import model
from app.clients.model import FromPerson, Purpose
from app.database import transaction
from app.jobs import service as jobs

TOOLS = [LOOK_UP, OPEN_SKILL, REMEMBER, PLAN, WRITE, EDIT, ADD_LAUNCH]
RUN_SECONDS = 120
WAITING_SHARE = 5
NEARLY_FULL = 0.9


def _choose(waiting: Sequence[Message], message_id: UUID, most_tokens: int) -> list[Message]:
    chosen = {message_id}
    left = most_tokens
    for message in reversed(waiting):
        left -= model.estimate_tokens([FromPerson(message.text)], [])
        if left < 0:
            break
        chosen.add(message.id)
    return [message for message in waiting if message.id in chosen]


async def answer(work: Work, message_id: UUID, token: str) -> None:
    owner = work.organization_id, work.user_id
    async with transaction() as session:
        waiting = await chat.list_waiting(session, *owner)
    if message_id not in {message.id for message in waiting}:
        return

    room = await model.read_room(Purpose.CHAT)
    answers = _choose(waiting, message_id, room // WAITING_SHARE)
    ids = [message.id for message in answers]
    writing = Writing(*owner, ids[0])
    await writing.start()
    tools_tokens = model.estimate_tokens([], [tool.input for tool in TOOLS])
    async with transaction() as session:
        page = await context.build(session, work, answers, room=room, tools_tokens=tools_tokens)
    try:
        answered = await loop.run(
            work, Purpose.CHAT, page.messages, TOOLS, writing, room=room, seconds=RUN_SECONDS
        )
    except model.Refused:
        async with transaction() as session:
            await chat.mark_refused(session, *owner, ids)
        raise

    is_nearly_full = page.chat_tokens > context.read_chat_share(room) * NEARLY_FULL
    async with transaction() as session:
        await chat.save_reply(
            session,
            *owner,
            answers=ids,
            text=answered.text,
            steps=answered.steps,
            run=work.run,
        )
        if page.has_left_out or is_nearly_full:
            await summary.ask(session, *owner)
        await jobs.require_finish(session, work.job_id, token)
