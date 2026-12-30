import logging
from uuid import UUID

from app.agent import service as agent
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


async def list_problems(session: AsyncSession, organization_id: UUID, role: str) -> list[Problem]:
    if ROLE_ORDER[Role(role)] < ROLE_ORDER[Role.ADMIN]:
        return []
    problems: list[Problem] = []
    if await search.needs_reembedding(session):
        problems.append("REEMBED_NEEDED")
    elif await search.is_behind(session, organization_id):
        problems.append("EMBEDDING_FAILING")
    if await agent.is_blocked(session, organization_id):
        problems.append("MODEL_BLOCKED")
    return problems
