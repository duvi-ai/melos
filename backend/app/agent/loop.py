from collections.abc import Callable
from contextlib import aclosing
from dataclasses import dataclass
from time import monotonic
from typing import Any

from app.agent import service as agent
from app.agent.page.texts import read_prompt
from app.agent.service import Caller
from app.agent.tools import AgentTool, Audience, Result, Work, use
from app.chat.schemas import Call, Step
from app.clients import model
from app.clients.model import (
    FromModel,
    FromPerson,
    FromTool,
    Message,
    Purpose,
    Reply,
    Thought,
    Tool,
    Usage,
)
from app.clients.model.calls import BYTES_PER_TOKEN
from app.config import get_settings

MOST_RESULT_TOKENS = 12_000
RESULTS_THAT_FIT = 10
OUT_OF_TIME = "Not done, because there was no time left."
NO_WORDS = "The model gave no answer in words, twice"
NOT_HANDED_IN = "The model didn't hand in its work"
LAST_ROUNDS = 3


@dataclass(frozen=True)
class Answer:
    text: str
    steps: list[Step]
    sent: list[Message]


@dataclass(frozen=True)
class Ending:
    prompt: str
    is_reached: Callable[[], bool]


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
                elif isinstance(part, Thought):
                    await audience.think(part.text)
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
    ending: Ending | None = None,
) -> Answer:
    sent = list(messages)
    offers = [tool.offer for tool in tools]
    inputs = [tool.input for tool in tools]
    answer_now = FromPerson(read_prompt(ending.prompt if ending else "answer_now"))
    most_result = min(MOST_RESULT_TOKENS, room // RESULTS_THAT_FIT)
    out_of_time_at = monotonic() + seconds
    steps: list[Step] = []
    was_empty = False
    last_rounds = 0

    while True:
        left = room - model.estimate_tokens(sent, inputs)
        must_answer = (
            len(steps) + 1 >= get_settings().agent_max_rounds
            or monotonic() >= out_of_time_at
            or left < 2 * most_result
        )
        if must_answer and sent[-1] != answer_now:
            sent.append(answer_now)
        last_rounds += must_answer
        if ending and last_rounds > LAST_ROUNDS:
            raise model.Unfit(NOT_HANDED_IN, Usage())
        may_use_tools = ending is not None or not must_answer
        answered = await _ask(work, purpose, sent, offers, audience, may_use_tools=may_use_tools)
        calls = answered.tool_calls if answered and may_use_tools else []
        if answered is None or not calls:
            if answered and answered.text.strip():
                if ending is None:
                    return Answer(answered.text.strip(), steps, sent)
                sent.append(answered)
            if was_empty:
                raise model.Unfit(NOT_HANDED_IN if ending else NO_WORDS, Usage())
            was_empty = True
            sent.append(answer_now)
            continue

        most_bytes = min(most_result, left // (2 * len(calls))) * BYTES_PER_TOKEN
        results = [
            await use(tools, work, call, audience, sent, most_bytes=most_bytes)
            if ending or monotonic() < out_of_time_at
            else Result(OUT_OF_TIME)
            for call in calls
        ]
        used = list(zip(calls, results, strict=True))
        was_empty = False
        sent += [answered, *(FromTool(call.id, result.text) for call, result in used)]
        steps.append(
            Step(
                text=answered.text,
                calls=[
                    Call(
                        name=call.name,
                        arguments=call.arguments,
                        result=result.text,
                        sources=result.sources,
                        suggestions=result.suggestions,
                    )
                    for call, result in used
                ],
            )
        )
        if ending and ending.is_reached():
            return Answer(answered.text.strip(), steps, sent)
