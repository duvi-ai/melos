import logging

from app.database import transaction
from app.jobs.models import Job
from app.jobs.registry import Lane, handles
from app.oauth import service_oauth as oauth

logger = logging.getLogger(__name__)


@handles("oauth.clean", lane=Lane.PLAN, daily=True)
async def clean_oauth(job: Job) -> None:
    async with transaction() as session:
        await oauth.clean(session)
    logger.info("oauth cleaned job_id=%s", job.id)
