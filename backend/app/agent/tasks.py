import logging

from app.agent import service as agent
from app.database import transaction
from app.jobs.models import Job
from app.jobs.registry import Lane, handles

logger = logging.getLogger(__name__)


@handles("agent.clean", lane=Lane.PLAN, daily=True)
async def clean_model_calls(job: Job) -> None:
    async with transaction() as session:
        await agent.clean(session)
    logger.info("model calls cleaned job_id=%s", job.id)
