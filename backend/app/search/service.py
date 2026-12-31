import logging
import math
from collections import Counter, defaultdict
from collections.abc import AsyncGenerator
from dataclasses import dataclass
from datetime import timedelta
from typing import Protocol
from uuid import UUID

from app.chat.models import Message
from app.chat.service import chat
from app.chat.service import search as ranked_messages
from app.chat.service.chat import MessageFilters
from app.clients import embeddings
from app.clients.embeddings import Vector
from app.config import DEFAULT_EMBEDDING_MODEL, get_settings
from app.database import AsyncSession, transaction
from app.errors import AppError
from app.jobs.errors import Blocked, Outside, TryLater
from app.posts.service import posts
from app.posts.service import search as ranked_posts
from app.posts.service.posts import PostFilters, PostRow
from app.search import repository as search_repo
from app.updates import service as updates
from app.updates import service_search as ranked_updates
from app.updates.service import UpdateFilters, UpdateRow
from app.updates.service_search import NearRow

logger = logging.getLogger(__name__)

MOST_FOUND = 20
MOST_RANKED = 50
RANK_OFFSET = 60
LEAST_MEANING = {DEFAULT_EMBEDDING_MODEL: 0.60}
LEAST_SAME_POST = {DEFAULT_EMBEDDING_MODEL: 0.85}
SAME_POST_AGE = timedelta(days=30)

MOST_CLOSE = 8
MOST_CLOSE_FROM_ONE_PERSON = 3
MOST_FURTHER = 2
LEAST_CLOSE = 0.30
MEANING_SHARE = 0.7
ENOUGH_FOR_AN_AVERAGE = 30

REEMBED_BATCH = 64
BEHIND_AFTER = timedelta(minutes=10)


@dataclass(frozen=True)
class Question:
    text: str
    vector: Vector | None


@dataclass(frozen=True)
class CloseUpdate:
    row: UpdateRow
    score: float
    linked: list[UUID]
    further: list[UpdateRow]


class Ranked[Filters](Protocol):
    async def rank_by_words(
        self,
        session: AsyncSession,
        organization_id: UUID,
        filters: Filters,
        *,
        query: str,
        limit: int,
    ) -> list[UUID]: ...

    async def rank_by_meaning(
        self,
        session: AsyncSession,
        organization_id: UUID,
        filters: Filters,
        *,
        vector: Vector,
        least: float,
        limit: int,
    ) -> list[UUID]: ...


class Unembedded(Protocol):
    @property
    def id(self) -> UUID: ...

    @property
    def text(self) -> str: ...


class Embeddable[Item: Unembedded](Protocol):
    async def get_unembedded(
        self, session: AsyncSession, organization_id: UUID, id: UUID, /
    ) -> Item | None: ...

    async def list_unembedded(
        self, session: AsyncSession, *, after: UUID | None, limit: int
    ) -> list[Item]: ...

    async def save_embedding(
        self, session: AsyncSession, embedded: Item, vector: Vector
    ) -> bool: ...


async def read_question(text: str) -> Question:
    try:
        return Question(text, await embeddings.embed_query(text))
    except (Blocked, Outside, TryLater) as error:
        logger.warning("Searching by words only reason=%s", error)
        return Question(text, None)


async def _can_compare(session: AsyncSession) -> bool:
    return await search_repo.get_model_everywhere(session) == get_settings().embedding_model


async def needs_reembedding(session: AsyncSession) -> bool:
    made_with = await search_repo.get_model_everywhere(session)
    return made_with is not None and made_with != get_settings().embedding_model


async def is_behind(session: AsyncSession, organization_id: UUID) -> bool:
    for ranked in (ranked_updates, ranked_posts, ranked_messages):
        if await ranked.has_unembedded(session, organization_id, older_than=BEHIND_AFTER):
            return True
    return False


def _fuse(rankings: list[list[UUID]]) -> list[UUID]:
    scores: defaultdict[UUID, float] = defaultdict(float)
    for ranking in rankings:
        for rank, found in enumerate(ranking, start=1):
            scores[found] += 1 / (RANK_OFFSET + rank)
    return sorted(scores, key=lambda found: scores[found], reverse=True)[:MOST_FOUND]


async def _rank[Filters](
    ranked: Ranked[Filters],
    session: AsyncSession,
    organization_id: UUID,
    question: Question,
    filters: Filters,
) -> list[UUID]:
    rankings = [
        await ranked.rank_by_words(
            session, organization_id, filters, query=question.text, limit=MOST_RANKED
        )
    ]
    if question.vector is not None and await _can_compare(session):
        rankings.append(
            await ranked.rank_by_meaning(
                session,
                organization_id,
                filters,
                vector=question.vector,
                least=LEAST_MEANING.get(get_settings().embedding_model, 0.0),
                limit=MOST_RANKED,
            )
        )
    return _fuse(rankings)


async def find(
    session: AsyncSession,
    organization_id: UUID,
    question: Question,
    filters: UpdateFilters,
) -> list[UpdateRow]:
    found = await _rank(ranked_updates, session, organization_id, question, filters)
    return await updates.list_by_ids(session, organization_id, found)


async def list_page(
    session: AsyncSession,
    organization_id: UUID,
    question: Question | None,
    filters: UpdateFilters,
    *,
    offset_id: UUID | None = None,
    limit: int,
) -> tuple[list[UpdateRow], bool, UUID | None]:
    if question is None:
        return await updates.list_page(
            session, organization_id, filters, offset_id=offset_id, limit=limit
        )
    if offset_id is not None:
        raise AppError("VALIDATION_FAILED", "A search has one page", 422)
    return await find(session, organization_id, question, filters), False, None


async def list_posts(
    session: AsyncSession,
    organization_id: UUID,
    question: Question | None,
    filters: PostFilters,
    *,
    offset_id: UUID | None = None,
    limit: int,
) -> tuple[list[PostRow], bool, UUID | None]:
    if question is None:
        return await posts.list_page(
            session, organization_id, filters, offset_id=offset_id, limit=limit
        )
    if offset_id is not None:
        raise AppError("VALIDATION_FAILED", "A search has one page", 422)
    found = await _rank(ranked_posts, session, organization_id, question, filters)
    return await posts.list_by_ids(session, organization_id, found), False, None


async def find_same_post(organization_id: UUID, user_id: UUID, text: str) -> PostRow | None:
    least = LEAST_SAME_POST.get(get_settings().embedding_model)
    if least is None:
        return None
    try:
        [vector] = await embeddings.embed_texts([text])
    except (Blocked, Outside, TryLater) as error:
        logger.warning("Not compared with the posts of others reason=%s", error)
        return None
    async with transaction() as session:
        if not await _can_compare(session):
            return None
        found = await ranked_posts.rank_by_meaning(
            session,
            organization_id,
            PostFilters(not_of=user_id, newer_than=SAME_POST_AGE),
            vector=vector,
            least=least,
            limit=1,
        )
        rows = await posts.list_by_ids(session, organization_id, found)
    return rows[0] if rows else None


async def list_messages(
    session: AsyncSession,
    organization_id: UUID,
    question: Question | None,
    filters: MessageFilters,
) -> list[Message]:
    if question is None:
        return await chat.list_between(session, organization_id, filters, limit=MOST_FOUND)
    found = await _rank(ranked_messages, session, organization_id, question, filters)
    return await chat.list_by_ids(session, organization_id, filters.user_id, found)


def _weigh_words(texts: list[set[str]]) -> dict[str, float]:
    used_by = Counter(word for words in texts for word in words)
    return {word: math.log(len(texts) / times) ** 2 for word, times in used_by.items()}


def _share_words(weights: dict[str, float], one: set[str], other: set[str]) -> float:
    def weigh(words: set[str]) -> float:
        return sum(weights[word] for word in words)

    size = math.sqrt(weigh(one) * weigh(other))
    return weigh(one & other) / size if size else 0.0


def _pick_close(opened_id: UUID, near: list[NearRow]) -> dict[UUID, float]:
    stems = {row.update_id: row.stems for row in near}
    opened = stems.get(opened_id)
    if opened is None:
        return {}
    weights = _weigh_words(list(stems.values()))
    scored = [
        (
            row,
            MEANING_SHARE * row.meaning
            + (1 - MEANING_SHARE) * _share_words(weights, opened, row.stems),
        )
        for row in near
        if row.update_id != opened_id
    ]
    scored.sort(key=lambda found: found[1], reverse=True)

    close: dict[UUID, float] = {}
    from_person: Counter[UUID] = Counter()
    for row, score in scored:
        if score < LEAST_CLOSE or len(close) == MOST_CLOSE:
            break
        if from_person[row.user_id] < MOST_CLOSE_FROM_ONE_PERSON:
            from_person[row.user_id] += 1
            close[row.update_id] = score
    return close


async def _find_close(
    session: AsyncSession, organization_id: UUID, update_ids: list[UUID]
) -> dict[UUID, dict[UUID, float]]:
    near: defaultdict[UUID, list[NearRow]] = defaultdict(list)
    for row in await ranked_updates.list_near(
        session,
        organization_id,
        update_ids,
        enough=ENOUGH_FOR_AN_AVERAGE,
        limit=MOST_RANKED + 1,
    ):
        near[row.opened_id].append(row)
    return {opened_id: _pick_close(opened_id, rows) for opened_id, rows in near.items()}


async def close_to(
    session: AsyncSession, organization_id: UUID, update_id: UUID
) -> list[CloseUpdate]:
    if not await _can_compare(session):
        return []
    around = (await _find_close(session, organization_id, [update_id])).get(update_id, {})
    if not around:
        return []
    beyond = await _find_close(session, organization_id, list(around))

    shown = {update_id, *around}
    further: dict[UUID, list[UUID]] = {}
    for id in around:
        further[id] = [other for other in beyond.get(id, {}) if other not in shown][:MOST_FURTHER]
        shown.update(further[id])
    rows = {row[0].id: row for row in await updates.list_by_ids(session, organization_id, [*shown])}

    ids = [id for id in around if id in rows]
    return [
        CloseUpdate(
            row=rows[id],
            score=around[id],
            linked=[
                other
                for other in ids[at + 1 :]
                if other in beyond.get(id, {}) or id in beyond.get(other, {})
            ],
            further=[rows[other] for other in further[id] if other in rows],
        )
        for at, id in enumerate(ids)
    ]


async def _embed[Item: Unembedded](source: Embeddable[Item], items: list[Item]) -> int:
    model = get_settings().embedding_model
    vectors = await embeddings.embed_texts([item.text for item in items])
    saved = 0
    for item, vector in zip(items, vectors, strict=True):
        async with transaction() as session:
            if await search_repo.hold_model_everywhere(session, model) == model:
                saved += await source.save_embedding(session, item, vector)
    return saved


async def _embed_one[Item: Unembedded](
    source: Embeddable[Item], organization_id: UUID, id: UUID
) -> None:
    async with transaction() as session:
        if await needs_reembedding(session):
            return
        item = await source.get_unembedded(session, organization_id, id)
    if item is not None:
        await _embed(source, [item])


async def embed_update(organization_id: UUID, update_id: UUID) -> None:
    await _embed_one(ranked_updates, organization_id, update_id)


async def embed_post(organization_id: UUID, post_id: UUID) -> None:
    await _embed_one(ranked_posts, organization_id, post_id)


async def embed_message(organization_id: UUID, message_id: UUID) -> None:
    await _embed_one(ranked_messages, organization_id, message_id)


async def _embed_all[Item: Unembedded](
    source: Embeddable[Item],
) -> AsyncGenerator[int]:
    after: UUID | None = None
    while True:
        async with transaction() as session:
            batch = await source.list_unembedded(session, after=after, limit=REEMBED_BATCH)
        if not batch:
            return
        yield await _embed(source, batch)
        after = batch[-1].id


async def reembed() -> AsyncGenerator[int]:
    async with transaction() as session:
        if await search_repo.change_model_everywhere(session, get_settings().embedding_model):
            await ranked_updates.forget_embeddings(session)
            await ranked_posts.forget_embeddings(session)
            await ranked_messages.forget_embeddings(session)
    async for saved in _embed_all(ranked_updates):
        yield saved
    async for saved in _embed_all(ranked_posts):
        yield saved
    async for saved in _embed_all(ranked_messages):
        yield saved
