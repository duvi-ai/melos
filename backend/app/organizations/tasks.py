import logging
from uuid import UUID

from app.clients import mail
from app.clients.mail_card import Card
from app.database import transaction
from app.jobs.models import Job
from app.jobs.registry import Lane, handles
from app.organizations import service_invites as invites

logger = logging.getLogger(__name__)


@handles(invites.MAIL_INVITE_KIND, lane=Lane.MAIL)
async def send_invite_email(job: Job) -> None:
    if job.organization_id is None:
        logger.warning("invite mail skipped missing organization job_id=%s", job.id)
        return
    invite_id = UUID(str(job.payload["invite_id"]))
    async with transaction() as session:
        prepared = await invites.prepare_invite_email(session, job.organization_id, invite_id)
    if prepared is None:
        logger.info("invite mail skipped job_id=%s", job.id)
        return
    email, url, org_name, inviter_name = prepared
    invited = "invited you." if inviter_name else "You were invited."
    known = f"{inviter_name} or {org_name}" if inviter_name else org_name
    title = f"Join {org_name} on Melos"
    card = Card(
        heading=title,
        person=inviter_name or "",
        lead=f"{invited} The invite works once, for {invites.INVITE_DAYS} days.",
        button="Accept invite",
        url=url,
        about=(
            "Melos turns the work your team finishes into LinkedIn posts, "
            "each in its writer's own voice."
        ),
        footer=f"If you don't know {known}, ignore this email.",
    )
    await mail.send(to=email, subject=title, card=card)
    logger.info("invite mail sent job_id=%s", job.id)
