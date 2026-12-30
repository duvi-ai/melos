import asyncio
import logging
from functools import lru_cache

from fastembed import TextEmbedding

from app.clients.embeddings.vectors import Vector
from app.config import DEFAULT_EMBEDDING_MODEL
from app.jobs.errors import Blocked

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _load(name: str) -> TextEmbedding:
    return TextEmbedding(name)


def _embed(name: str, texts: list[str], question: bool) -> list[Vector]:
    try:
        model = _load(name)
    except ValueError as exc:
        logger.warning("The embedding model could not be loaded name=%s", name)
        raise Blocked(f"EMBEDDING_MODEL {name} could not be loaded") from exc
    embed = model.query_embed if question else model.embed
    return [vector.tolist() for vector in embed(texts)]


async def embed(name: str, texts: list[str], *, question: bool) -> list[Vector]:
    return await asyncio.to_thread(_embed, name, texts, question)


if __name__ == "__main__":
    _load(DEFAULT_EMBEDDING_MODEL.removeprefix("local:"))
