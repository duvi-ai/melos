from collections.abc import Sequence
from uuid import UUID

from app.agent import loop
from app.agent.page import context
from app.agent.runs import summary
from app.agent.tools import Work
from app.agent.tools.launches.add_launch import ADD_LAUNCH
from app.agent.tools.launches.update_launch import UPDATE_LAUNCH
from app.agent.tools.launches.update_launch_part import UPDATE_LAUNCH_PART
from app.agent.tools.organization.update_member import UPDATE_MEMBER
from app.agent.tools.organization.update_organization import UPDATE_ORGANIZATION
from app.agent.tools.organization.update_team import UPDATE_TEAM
from app.agent.tools.person.delete_update import DELETE_UPDATE
from app.agent.tools.person.remember import REMEMBER
from app.agent.tools.person.update_profile import UPDATE_PROFILE
from app.agent.tools.posts.comment import COMMENT
from app.agent.tools.posts.edit import EDIT
from app.agent.tools.posts.plan import PLAN
from app.agent.tools.posts.update_post import UPDATE_POST
from app.agent.tools.posts.write import WRITE
from app.agent.tools.reading.look_up import LOOK_UP
from app.agent.tools.reading.open_skill import OPEN_SKILL
from app.agent.tools.reading.search_web import SEARCH_WEB
from app.chat.models import Message
from app.chat.service import chat
from app.chat.service.writing import Writing
from app.clients import model
from app.clients.model import FromPerson, Purpose
from app.database import transaction
from app.jobs import service as jobs

TOOLS = [
    LOOK_UP,
    OPEN_SKILL,
    REMEMBER,
    PLAN,
    WRITE,
    EDIT,
    UPDATE_POST,
    COMMENT,
    ADD_LAUNCH,
    UPDATE_LAUNCH,
    UPDATE_LAUNCH_PART,
    UPDATE_PROFILE,
    UPDATE_ORGANIZATION,
    UPDATE_MEMBER,
    UPDATE_TEAM,
    DELETE_UPDATE,
]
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

    tools = [*TOOLS, SEARCH_WEB] if model.can_read_web() else TOOLS
    room = await model.read_room(Purpose.CHAT)
    answers = _choose(waiting, message_id, room // WAITING_SHARE)
    ids = [message.id for message in answers]
    writing = Writing(*owner, ids[0])
    await writing.start()
    tools_tokens = model.estimate_tokens([], [tool.input for tool in tools])
    async with transaction() as session:
        page = await context.build(session, work, answers, room=room, tools_tokens=tools_tokens)
    try:
        answered = await loop.run(
            work, Purpose.CHAT, page.messages, tools, writing, room=room, seconds=RUN_SECONDS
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
