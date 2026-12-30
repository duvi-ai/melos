import logging

from app.database import transaction
from app.jobs import service as jobs
from app.jobs.models import Job
from app.jobs.registry import Lane, handles

logger = logging.getLogger(__name__)


@handles(jobs.CLEAN_KIND, lane=Lane.PLAN, daily=True)
async def clean_old_jobs(job: Job) -> None:
    async with transaction() as session:
        removed = await jobs.clean_old_done(session)
    logger.info("jobs cleaned job_id=%s removed=%d", job.id, removed)
