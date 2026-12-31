from uuid import UUID

from app.chat.service.chat import EMBED_KIND as EMBED_MESSAGE_KIND
from app.jobs.models import Job
from app.jobs.registry import Lane, handles
from app.posts.service.versions import EMBED_KIND as EMBED_POST_KIND
from app.search import service as search
from app.updates.service import EMBED_KIND as EMBED_UPDATE_KIND


@handles(EMBED_UPDATE_KIND, lane=Lane.WRITE)
async def embed_update(job: Job) -> None:
    if job.organization_id is not None:
        await search.embed_update(job.organization_id, UUID(str(job.payload["update_id"])))


@handles(EMBED_POST_KIND, lane=Lane.WRITE, repeats=True)
async def embed_post(job: Job) -> None:
    if job.organization_id is not None:
        await search.embed_post(job.organization_id, UUID(str(job.payload["post_id"])))


@handles(EMBED_MESSAGE_KIND, lane=Lane.WRITE)
async def embed_message(job: Job) -> None:
    if job.organization_id is not None:
        await search.embed_message(job.organization_id, UUID(str(job.payload["message_id"])))
