from app.clients.embeddings import local, openai
from app.clients.embeddings.vectors import Vector, move_average, to_unit
from app.config import get_settings

__all__ = ["Vector", "embed_query", "embed_texts", "move_average"]


async def _embed(texts: list[str], *, question: bool) -> list[Vector]:
    provider, _, name = get_settings().embedding_model.partition(":")
    if provider == "openai":
        vectors = await openai.embed(name, texts)
    else:
        vectors = await local.embed(name, texts, question=question)
    return [to_unit(vector) for vector in vectors]


async def embed_texts(texts: list[str]) -> list[Vector]:
    return await _embed(texts, question=False)


async def embed_query(text: str) -> Vector:
    return (await _embed([text], question=True))[0]
