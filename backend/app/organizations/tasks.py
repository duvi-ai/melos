import logging
from html import escape
from uuid import UUID

from app.clients import mail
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
    who = f"{inviter_name} invited you" if inviter_name else "You were invited"
    note = f"This invite expires in {invites.INVITE_DAYS} days."
    text = f"{who} to join {org_name} on Melos:\n\n{url}\n\n{note}\n"
    html = (
        f"<p>{escape(who)} to join <strong>{escape(org_name)}</strong> on Melos:</p>"
        f'<p><a href="{url}">Accept invite</a></p>'
        f"<p>{note}</p>"
    )
    await mail.send(to=email, subject=f"Join {org_name} on Melos", text=text, html=html)
    logger.info("invite mail sent job_id=%s", job.id)
