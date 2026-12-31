import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from uuid import UUID

from app.agent.page.texts import level
from app.database import transaction
from app.organizations import service as orgs
from app.posts.service import posts
from app.posts.service.posts import PostRow
from app.search import service as search
from app.updates import service as updates


@dataclass(frozen=True)
class Problem:
    key: str
    advice: str = field(compare=False)
    question: str = field(compare=False)
    breaks_rule: bool = field(default=True, compare=False)


def _uses(text: str, word: str) -> bool:
    return bool(re.search(rf"(?<!\w){re.escape(level(word))}(?!\w)", level(text), re.IGNORECASE))


def check_length(text: str) -> list[Problem]:
    over = posts.count_characters(text) - posts.MOST_CHARACTERS
    if over <= 0:
        return []
    return [
        Problem(
            "length",
            f"It is {over} characters over LinkedIn's limit of 3,000. Cut whole ideas.",
            "This came out too long for LinkedIn. Which part can go?",
        )
    ]


def check_banned(text: str, words: Iterable[str]) -> list[Problem]:
    return [
        Problem(
            f"banned:{word}",
            f'It uses "{word}", which this person never uses. Say it another way.',
            f"I couldn't say this without “{word}”, a word you never use. How would you say it?",
        )
        for word in words
        if _uses(text, word)
    ]


def check_private(text: str, words: Iterable[str]) -> list[Problem]:
    return [
        Problem(
            f"private:{word}",
            f'It uses "{word}", which the organization keeps private. Take it out.',
            f"I couldn't tell this without “{word}”, which is private here. What can it say?",
        )
        for word in words
        if _uses(text, word)
    ]


def check_same(found: PostRow | None) -> list[Problem]:
    if found is None:
        return []
    post, author, _ = found
    about = f' about "{post.topic}"' if post.topic else ""
    return [
        Problem(
            f"same:{post.id}",
            f"It is nearly the same as a post by {author.name}{about}. Tell another part of it, "
            "the one only this person can tell.",
            f"{author.name} has a post close to this one. What part of it is yours to tell?",
            breaks_rule=False,
        )
    ]


def check_sources(given: Sequence[UUID], known: Iterable[UUID]) -> list[Problem]:
    made_up = set(given) - set(known)
    if not made_up:
        return []
    return [
        Problem(
            "sources",
            f"There is no update with these ids: {', '.join(sorted(map(str, made_up)))}. "
            "Use only ids you were given or looked up.",
            "I couldn't find where some of this comes from. What happened, in your words?",
        )
    ]


async def check(
    organization_id: UUID, user_id: UUID, text: str, update_ids: Sequence[UUID] = ()
) -> list[Problem]:
    async with transaction() as session:
        organization = await orgs.get_organization(session, organization_id)
        member = await orgs.get_member(session, organization_id, user_id)
        named = await updates.list_by_ids(session, organization_id, list(update_ids))
    return [
        *check_length(text),
        *check_banned(text, member.banned_words),
        *check_private(text, organization.private_words),
        *check_same(await search.find_same_post(organization_id, user_id, text)),
        *check_sources(update_ids, [row[0].id for row in named]),
    ]
