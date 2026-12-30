import logging

from app.database import transaction
from app.jobs.models import Job
from app.jobs.registry import Lane, handles
from app.oauth import service_oauth as oauth_flow

logger = logging.getLogger(__name__)


@handles(oauth_flow.CLEAN_KIND, lane=Lane.PLAN)
async def clean_expired_oauth(job: Job) -> None:
    async with transaction() as session:
        removed = await oauth_flow.clean_expired(session)
    logger.info("oauth cleaned job_id=%s removed=%d", job.id, removed)
