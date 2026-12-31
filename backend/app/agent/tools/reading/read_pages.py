from typing import Annotated

from pydantic import Field

from app.agent.tools import AgentTool
from app.agent.tools.reading.search_web import (
    MOST_LINKS,
    SECONDS,
    Link,
    Question,
    ask_web,
    describe_links,
    refuse_unknown,
)
from app.schemas import Body

NAME = "read_pages"


class ReadPages(Body):
    question: Question
    links: Annotated[
        list[Link],
        Field(
            min_length=1,
            max_length=MOST_LINKS,
            description="Pages to read, only ones that stand in something you read",
        ),
    ]


READ_PAGES = AgentTool(
    name=NAME,
    description="""\
Read web pages somebody gave a link to. It gives back an answer from those pages.

Use it when what they ask depends on a page they linked, such as a price or a number to check. It \
can't search: when there is no link, say that they can ask you in the chat, where you can.
The question leaves the organization, so never put a private word, a note or a plan into it.""",
    input=ReadPages,
    describe=lambda given: describe_links(given.links),
    run=lambda work, given: ask_web(work, given.question, given.links, may_search=False),
    is_material=True,
    seconds=SECONDS,
    refuse=lambda given, sent: refuse_unknown(given.question, given.links, sent),
)
