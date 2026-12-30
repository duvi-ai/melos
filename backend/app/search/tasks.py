from uuid import UUID

from app.jobs.models import Job
from app.jobs.registry import Lane, handles
from app.search import service as search
from app.updates.service import EMBED_KIND


@handles(EMBED_KIND, lane=Lane.WRITE)
async def embed_update(job: Job) -> None:
    if job.organization_id is not None:
        await search.embed_update(job.organization_id, UUID(str(job.payload["update_id"])))
