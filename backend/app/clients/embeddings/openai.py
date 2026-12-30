from functools import lru_cache

import openai
from langchain_openai import OpenAIEmbeddings
from pydantic import SecretStr

from app.clients.embeddings.vectors import Vector
from app.clients.openai import is_out_of_money
from app.config import get_settings
from app.jobs.errors import Blocked, Outside, TryLater

TIMEOUT_SECONDS = 20.0
NO_KEY = "none"


@lru_cache(maxsize=1)
def _connect(name: str) -> OpenAIEmbeddings:
    settings = get_settings()
    return OpenAIEmbeddings(
        model=name,
        api_key=SecretStr(settings.embedding_api_key or NO_KEY),
        base_url=settings.embedding_base_url or None,
        max_retries=0,
        timeout=TIMEOUT_SECONDS,
        check_embedding_ctx_length=False,
    )


async def embed(name: str, texts: list[str]) -> list[Vector]:
    try:
        return await _connect(name).aembed_documents(texts)
    except openai.RateLimitError as exc:
        if is_out_of_money(exc):
            raise Blocked("The account behind EMBEDDING_API_KEY has reached its limit") from exc
        raise TryLater from exc
    except (openai.AuthenticationError, openai.PermissionDeniedError) as exc:
        raise Blocked("EMBEDDING_API_KEY was refused") from exc
    except openai.NotFoundError as exc:
        raise Blocked(f"No embedding model {name} at this address") from exc
    except openai.OpenAIError as exc:
        raise Outside(f"Embedding error: {type(exc).__name__}") from exc
