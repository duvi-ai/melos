import logging

from app.database import AsyncSession
from app.errors import AppError
from app.health import repository

logger = logging.getLogger(__name__)


async def check(session: AsyncSession) -> None:
    try:
        await repository.ping(session)
    except Exception as exc:
        logger.warning("The database is not answering", exc_info=exc)
        raise AppError("NOT_READY", "The database is not answering", 503) from exc
