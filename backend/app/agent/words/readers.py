import logging
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from app.agent import service as agent
from app.agent.page.texts import level, mark_material, read_prompt
from app.agent.service import Caller
from app.clients import model
from app.clients.model import FromPerson, Purpose, Rules

logger = logging.getLogger(__name__)

MOST_FINDINGS = 8


class Finding(BaseModel):
    words: Annotated[str, Field(description="The exact words from the draft, one sentence at most")]
    kind: Annotated[
        Literal["not_supported", "private", "credit", "machine"],
        Field(
            description="not_supported: nothing you were given says it. private: a customer's "
            "name, or money. credit: someone else's work told as the author's. machine: a "
            "sentence no person would write"
        ),
    ]
    problem: Annotated[str, Field(description="What is wrong, in one short sentence")]


class Findings(BaseModel):
    findings: Annotated[
        list[Finding], Field(description="Empty when the draft can go out as it is")
    ]


async def read_fresh(
    caller: Caller, draft: str, *, author: str, facts: str, voice: str
) -> list[Finding]:
    page = "\n\n".join(
        [
            f"The author is {author}.",
            mark_material("what is known", facts),
            mark_material("how the author writes", voice) if voice else "",
            mark_material("the draft", draft),
        ]
    )
    try:
        answered = await agent.answer(
            caller, Purpose.READ, [Rules(read_prompt("fresh_reader")), FromPerson(page)], Findings
        )
    except model.Unusable as error:
        logger.warning("draft not read by the fresh reader error=%s", error)
        return []
    text = level(draft)
    real = [found for found in answered.findings if level(found.words).strip() in text]
    return real[:MOST_FINDINGS]
