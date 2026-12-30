from contextlib import aclosing
from dataclasses import dataclass
from time import monotonic
from typing import Any

from app.agent import service as agent
from app.agent.service import Caller
from app.agent.texts import read_prompt
from app.agent.tools import AgentTool, Audience, Work, use
from app.chat.schemas import Call, Step
from app.clients import model
from app.clients.model import FromModel, FromPerson, FromTool, Message, Purpose, Reply, Tool, Usage
from app.clients.model.calls import BYTES_PER_TOKEN
from app.config import get_settings

MOST_RESULT_TOKENS = 12_000
RESULTS_THAT_FIT = 10
OUT_OF_TIME = "Not done, because there was no time left."
NO_WORDS = "The model gave no answer in words, twice"


@dataclass(frozen=True)
class Answer:
    text: str
    steps: list[Step]


async def _ask(
    work: Work,
    purpose: Purpose,
    messages: list[Message],
    offers: list[Tool],
    audience: Audience,
    *,
    may_use_tools: bool,
) -> FromModel | None:
    caller = Caller(work.organization_id, work.user_id)
    answered: FromModel | None = None
    try:
        async with aclosing(
            agent.stream(caller, purpose, messages, offers, may_use_tools=may_use_tools)
        ) as parts:
            async for part in parts:
                if isinstance(part, Reply):
                    answered = part.message
                else:
                    await audience.add(part)
    except model.Unfit:
        return None
    await audience.send_rest()
    return answered


async def run(
    work: Work,
    purpose: Purpose,
    messages: list[Message],
    tools: list[AgentTool[Any]],
    audience: Audience,
    *,
    room: int,
    seconds: int,
) -> Answer:
    sent = list(messages)
    offers = [tool.offer for tool in tools]
    inputs = [tool.input for tool in tools]
    answer_now = FromPerson(read_prompt("answer_now"))
    most_result = min(MOST_RESULT_TOKENS, room // RESULTS_THAT_FIT)
    out_of_time_at = monotonic() + seconds
    steps: list[Step] = []
    was_empty = False

    while True:
        left = room - model.estimate_tokens(sent, inputs)
        must_answer = (
            len(steps) + 1 >= get_settings().agent_max_rounds
            or monotonic() >= out_of_time_at
            or left < 2 * most_result
        )
        if must_answer and sent[-1] != answer_now:
            sent.append(answer_now)
        answered = await _ask(work, purpose, sent, offers, audience, may_use_tools=not must_answer)
        calls = answered.tool_calls if answered and not must_answer else []
        if answered is None or not calls:
            if answered and answered.text.strip():
                return Answer(answered.text.strip(), steps)
            if was_empty:
                raise model.Unfit(NO_WORDS, Usage())
            was_empty = True
            sent.append(answer_now)
            continue

        most_bytes = min(most_result, left // (2 * len(calls))) * BYTES_PER_TOKEN
        results = [
            await use(tools, work, call, audience, most_bytes=most_bytes)
            if monotonic() < out_of_time_at
            else OUT_OF_TIME
            for call in calls
        ]
        used = list(zip(calls, results, strict=True))
        was_empty = False
        sent += [answered, *(FromTool(call.id, said) for call, said in used)]
        steps.append(
            Step(
                text=answered.text,
                calls=[
                    Call(name=call.name, arguments=call.arguments, result=said)
                    for call, said in used
                ],
            )
        )
