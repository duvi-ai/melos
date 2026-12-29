import logging
from uuid import UUID

from app.auth import service as auth
from app.clients import mail
from app.database import transaction
from app.jobs.models import Job
from app.jobs.registry import Lane, handles

logger = logging.getLogger(__name__)


@handles(auth.MAIL_SIGN_IN_KIND, lane=Lane.MAIL)
async def send_sign_in_link(job: Job) -> None:
    link_id = UUID(str(job.payload["link_id"]))
    async with transaction() as session:
        prepared = await auth.prepare_link_email(session, link_id)
    if prepared is None:
        logger.info("sign-in mail skipped job_id=%s", job.id)
        return
    email, url = prepared
    text = f"Sign in to Melos:\n\n{url}\n\nThis link works once and expires in 15 minutes.\n"
    html = (
        "<p>Sign in to Melos:</p>"
        f'<p><a href="{url}">Open sign-in page</a></p>'
        "<p>This link works once and expires in 15 minutes.</p>"
    )
    await mail.send(to=email, subject="Your Melos sign-in link", text=text, html=html)
    logger.info("sign-in mail sent job_id=%s", job.id)
