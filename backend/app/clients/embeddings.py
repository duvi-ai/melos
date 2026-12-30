import asyncio
import logging
import math
from functools import lru_cache

import openai
from fastembed import TextEmbedding
from langchain_openai import OpenAIEmbeddings
from pydantic import SecretStr

from app.config import DEFAULT_EMBEDDING_MODEL, get_settings
from app.jobs.errors import Blocked, Outside, TryLater

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 20.0

type Vector = list[float]


def _unit(vector: Vector) -> Vector:
    length = math.hypot(*vector)
    return [value / length for value in vector] if length else vector


@lru_cache(maxsize=1)
def _load_local(name: str) -> TextEmbedding:
    return TextEmbedding(name)


def _embed_locally(name: str, texts: list[str], *, question: bool) -> list[Vector]:
    try:
        model = _load_local(name)
    except ValueError as exc:
        logger.warning("The embedding model could not be loaded name=%s", name)
        raise Blocked(f"EMBEDDING_MODEL {name} could not be loaded") from exc
    embed = model.query_embed if question else model.embed
    return [vector.tolist() for vector in embed(texts)]


@lru_cache(maxsize=1)
def _openai(name: str, key: str) -> OpenAIEmbeddings:
    return OpenAIEmbeddings(
        model=name,
        api_key=SecretStr(key),
        max_retries=0,
        timeout=TIMEOUT_SECONDS,
        check_embedding_ctx_length=False,
    )


async def _embed_with_openai(name: str, texts: list[str]) -> list[Vector]:
    try:
        return await _openai(name, get_settings().embedding_api_key).aembed_documents(texts)
    except openai.RateLimitError as exc:
        if exc.code == "insufficient_quota":
            raise Blocked("OpenAI's spending limit is reached") from exc
        raise TryLater from exc
    except (openai.AuthenticationError, openai.PermissionDeniedError) as exc:
        raise Blocked("OpenAI refused EMBEDDING_API_KEY") from exc
    except openai.NotFoundError as exc:
        raise Blocked(f"OpenAI has no embedding model {name}") from exc
    except openai.OpenAIError as exc:
        raise Outside(f"OpenAI error: {type(exc).__name__}") from exc


async def _embed(texts: list[str], *, question: bool) -> list[Vector]:
    provider, _, name = get_settings().embedding_model.partition(":")
    if provider == "openai":
        vectors = await _embed_with_openai(name, texts)
    else:
        vectors = await asyncio.to_thread(_embed_locally, name, texts, question=question)
    return [_unit(vector) for vector in vectors]


async def embed_texts(texts: list[str]) -> list[Vector]:
    return await _embed(texts, question=False)


async def embed_query(text: str) -> Vector:
    return (await _embed([text], question=True))[0]


def move_average(
    average: Vector | None, count: int, vector: Vector, step: int
) -> tuple[Vector | None, int]:
    moved = count + step
    if moved <= 0:
        return None, 0
    if average is None:
        return vector, moved
    return [
        old + step * (new - old) / moved for old, new in zip(average, vector, strict=True)
    ], moved


if __name__ == "__main__":
    _load_local(DEFAULT_EMBEDDING_MODEL.removeprefix("local:"))
