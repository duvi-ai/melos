import logging

from app.database import AsyncSession
from app.errors import AppError
from app.health import repository
from app.health.schemas import Problem
from app.organizations.models import ROLE_ORDER, Role
from app.search import service as search

logger = logging.getLogger(__name__)


async def check(session: AsyncSession) -> None:
    try:
        await repository.ping(session)
    except Exception as exc:
        logger.warning("The database is not answering", exc_info=exc)
        raise AppError("NOT_READY", "The database is not answering", 503) from exc


async def list_problems(session: AsyncSession, role: str) -> list[Problem]:
    if ROLE_ORDER[Role(role)] < ROLE_ORDER[Role.ADMIN]:
        return []
    return ["REEMBED_NEEDED"] if await search.needs_reembedding(session) else []
