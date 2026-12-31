import re
from collections.abc import Sequence
from typing import Annotated
from urllib.parse import urlsplit

from pydantic import Field

from app.agent import service as agent
from app.agent.page.texts import read_prompt
from app.agent.service import Caller
from app.agent.tools import AgentTool, Result, Work
from app.chat.schemas import Source
from app.clients.model import FromModel, FromPerson, Message, Rules
from app.schemas import Body, Text

NAME = "search_web"
SECONDS = 60
MOST_LINKS = 5
UNKNOWN_LINK = (
    "Nobody gave you one of these links. Call again without it, and say in the question which page "
    "you mean."
)
LINK = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)


Question = Annotated[
    Text,
    Field(
        min_length=1,
        max_length=500,
        description="What you want to know, in one or two sentences somebody outside understands",
    ),
]
Link = Annotated[Text, Field(min_length=1, max_length=2000)]


class SearchWeb(Body):
    question: Question
    links: Annotated[
        list[Link],
        Field(
            default_factory=list,
            max_length=MOST_LINKS,
            description="Pages to read, only ones that stand in this chat or in something you "
            "read. Without one, name the page in the question and it is searched for",
        ),
    ]


def _shorten(link: str) -> str:
    return re.sub(r"^(?:https?://)?(?:www\.)?", "", link.strip().lower()).rstrip("/.,;:!?)\"'")


def refuse_unknown(question: str, links: list[str], sent: Sequence[Message]) -> str | None:
    read = "\n".join(message.text for message in sent if not isinstance(message, FromModel)).lower()
    links = [*links, *LINK.findall(question)]
    return None if all(_shorten(link) in read for link in links) else UNKNOWN_LINK


def describe_links(links: list[str]) -> str:
    names = [urlsplit(link if "//" in link else f"//{link}").hostname for link in links]
    return f"Reading {', '.join(dict.fromkeys(name for name in names if name))}"


async def ask_web(work: Work, question: str, links: list[str], *, may_search: bool) -> Result:
    listed = "\n".join(["", "Links:", *links]) if links else ""
    found = await agent.search(
        Caller(work.organization_id, work.user_id),
        [Rules(read_prompt(NAME)), FromPerson(f"{question}{listed}")],
        may_search=may_search,
    )
    sources = [Source(url=source.url, title=source.title) for source in found.sources]
    cited = "\n".join(f"- {source.title}: {source.url}" for source in sources)
    return Result(
        f"{found.text}\n\nFrom these pages:\n{cited}" if cited else found.text,
        sources,
        found.suggestions,
    )


SEARCH_WEB = AgentTool(
    name=NAME,
    description="""\
Search the web, or read pages somebody gave a link to. It gives back an answer and the pages it \
comes from, which the person sees under your reply.

Use it when they ask about something outside the organization, give a link, or when the answer \
may have changed since you learned it, such as a price, a version or a competitor.
Not for what people here did, use look_up. The question leaves the organization, so never put a \
private word, a note or a plan into it.""",
    input=SearchWeb,
    describe=lambda given: describe_links(given.links) if given.links else "Searching the web",
    run=lambda work, given: ask_web(work, given.question, given.links, may_search=True),
    is_material=True,
    seconds=SECONDS,
    refuse=lambda given, sent: refuse_unknown(given.question, given.links, sent),
)
