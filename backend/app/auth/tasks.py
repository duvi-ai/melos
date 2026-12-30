import logging
from uuid import UUID

from app.auth import service as auth
from app.clients import mail
from app.clients.mail_card import Card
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
    card = Card(
        heading="Sign in to Melos",
        lead=f"Press the button and you're in. It works once, for {auth.LINK_MINUTES} minutes.",
        button="Sign in",
        url=url,
        footer=(
            "You got this because someone asked for a sign-in link with this address. "
            "If it wasn't you, ignore it. Nobody gets in without this email."
        ),
    )
    await mail.send(to=email, subject="Your Melos sign-in link", card=card)
    logger.info("sign-in mail sent job_id=%s", job.id)


@handles("auth.clean", lane=Lane.PLAN, daily=True)
async def clean_sign_ins(job: Job) -> None:
    async with transaction() as session:
        await auth.clean(session)
    logger.info("sign-ins cleaned job_id=%s", job.id)
