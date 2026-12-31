from typing import Annotated
from uuid import UUID

from pydantic import Field

from app.agent.tools import AgentTool, Work
from app.agent.words import checks, edits
from app.agent.words.edits import Change
from app.chat.service import chat
from app.database import transaction
from app.errors import AppError
from app.posts.service import posts, versions
from app.schemas import Body, Line

NAME = "edit"
MOST_CHANGES = 10


class Edit(Body):
    post_id: Annotated[UUID, Field(description="The post to change")]
    changes: Annotated[
        list[Change],
        Field(
            min_length=1,
            max_length=MOST_CHANGES,
            description="Each replaces some words. All are made, or none",
        ),
    ]
    summary: Annotated[
        Line,
        Field(
            min_length=1,
            max_length=60,
            description="What you did, in three to six words, such as: Made the first line shorter",
        ),
    ]


async def _edit(work: Work, given: Edit) -> str:
    owner = work.organization_id, work.user_id
    async with transaction() as session:
        opened = await posts.get(session, *owner, given.post_id)
    if opened.person.id != work.user_id:
        raise AppError("NOT_YOUR_POST", "Only the author can change this post", 403)
    if opened.version is None or not opened.version.text.strip():
        raise AppError("VALIDATION_FAILED", "Nothing is written yet. Use write.", 409)

    if opened.is_writing:
        raise AppError("ALREADY_WRITING", "You are writing this one again right now.", 409)

    before = opened.version.text
    text = edits.apply(before, given.changes)
    if text == before.strip():
        return "The post already says exactly this."
    known = await checks.check(*owner, before)
    problems = [
        problem
        for problem in await checks.check(*owner, text)
        if problem.breaks_rule and problem not in known
    ]
    async with transaction() as session:
        saved, is_current = await versions.save_from_melos(
            session,
            *owner,
            given.post_id,
            text,
            request=f"Tried: {given.summary}" if problems else given.summary,
            based_on=versions.see(opened.version),
            question=opened.post.question,
            needs_answer=opened.post.state == "question",
            is_refused=bool(problems),
        )
        if is_current:
            await chat.add_action(
                session,
                *owner,
                key=work.get_key(NAME, given),
                kind="post_changed",
                target_id=given.post_id,
                before={"topic": opened.post.topic, "version_id": str(opened.version.id)},
                after={
                    "summary": given.summary,
                    "version_id": str(saved.id),
                    "changes": [change.model_dump() for change in given.changes],
                },
            )
    if problems:
        advice = " ".join(problem.advice for problem in problems)
        return f"Not changed, the post is as it was. {advice}"
    if not is_current:
        return (
            "They changed the post while you were working, so theirs stayed and yours is in "
            "History. Tell them."
        )
    return "Changed. They see what is different under your answer, so don't repeat it."


EDIT = AgentTool(
    name=NAME,
    description="""\
Change words in a post of this person. Give the exact words that are there and the words to put \
in their place. Everything else stays as it is.

Use it when they ask for a change, and only for what they asked. Not to rewrite the whole post, \
use write. Not when they ask for your opinion: then say it, and change nothing.""",
    input=Edit,
    describe=lambda _: "Changing the post",
    run=_edit,
)
