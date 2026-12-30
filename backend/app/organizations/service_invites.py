import secrets
from datetime import datetime
from uuid import UUID

from app.auth import service as auth
from app.config import get_settings
from app.database import AsyncSession
from app.errors import AppError
from app.events import service as events
from app.jobs import service as jobs
from app.organizations import repository as orgs_repo
from app.organizations import repository_invites as invites_repo
from app.organizations import service as orgs
from app.organizations.models import Invite, Membership, Organization, Role
from app.paging import check_cursor, cut_page
from app.users import service as users
from app.users.models import User

MAIL_INVITE_KIND = "mail.invite"
INVITE_DAYS = 7


def build_invite_url(token: str) -> str:
    return f"{get_settings().public_url}/join#token={token}"


async def list_pending_invites(
    session: AsyncSession, organization_id: UUID, *, offset_id: UUID | None, limit: int
) -> tuple[list[Invite], bool, UUID | None]:
    cursor = None
    if offset_id is not None:
        cursor = check_cursor(await invites_repo.get_invite(session, organization_id, offset_id))
    rows = await invites_repo.list_pending(session, organization_id, cursor=cursor, limit=limit)
    return cut_page(rows, limit, lambda invite: invite.id)


async def create_invite(
    session: AsyncSession,
    organization_id: UUID,
    *,
    actor: Membership,
    email: str,
    role_name: str,
    team_id: UUID | None,
) -> Invite:
    role = Role(role_name)
    orgs.check_role_grant(Role(actor.role), role)
    normalized = users.normalize_email(email)

    existing_user = await users.get_by_email(session, normalized)
    if existing_user is not None:
        existing_member = await orgs_repo.get_membership(
            session,
            organization_id,
            existing_user.id,
        )
        if existing_member is not None:
            raise AppError("ALREADY_MEMBER", "That person is already in this organization", 409)

    if team_id is not None:
        team = await orgs_repo.get_team(session, organization_id, team_id)
        if team is None:
            raise AppError("TEAM_NOT_FOUND", "Team not found", 404)

    invite = await invites_repo.upsert_pending_invite(
        session,
        organization_id,
        email=normalized,
        role=role,
        team_id=team_id,
        invited_by=actor.user_id,
    )
    await jobs.add(
        session,
        MAIL_INVITE_KIND,
        organization_id=organization_id,
        payload={"invite_id": str(invite.id)},
    )
    return invite


async def delete_invite(session: AsyncSession, organization_id: UUID, invite_id: UUID) -> None:
    deleted = await invites_repo.delete_invite(session, organization_id, invite_id)
    if not deleted:
        raise AppError("INVITE_NOT_FOUND", "Invite not found", 404)


async def prepare_invite_email(
    session: AsyncSession,
    organization_id: UUID,
    invite_id: UUID,
) -> tuple[str, str, str, str | None] | None:
    found = await invites_repo.get_invite_for_mail(session, organization_id, invite_id)
    if found is None:
        return None
    invite, organization, inviter = found
    token = secrets.token_urlsafe(32)
    updated = await invites_repo.set_invite_token(
        session,
        organization_id,
        invite.id,
        token_hash=auth.hash_token(token),
        days_valid=INVITE_DAYS,
    )
    if updated is None:
        return None
    return (
        invite.email,
        build_invite_url(token),
        organization.name,
        inviter.name if inviter is not None else None,
    )


async def look_up_invite(
    session: AsyncSession,
    token: str,
) -> tuple[Invite, Organization, User | None]:
    found = await invites_repo.look_up_by_token_hash(session, auth.hash_token(token))
    if found is None:
        raise AppError("LINK_EXPIRED", "This invite has expired or was already used", 410)
    return found


async def accept_invite(
    session: AsyncSession,
    token: str,
) -> tuple[str, datetime, User, Organization, Membership]:
    invite = await invites_repo.consume_invite(session, auth.hash_token(token))
    if invite is None:
        raise AppError("LINK_EXPIRED", "This invite has expired or was already used", 410)

    org = await orgs_repo.get_organization(session, invite.organization_id)
    if org is None:
        raise AppError("LINK_EXPIRED", "This invite has expired or was already used", 410)

    user = await users.create_if_missing(session, invite.email)
    membership = await orgs_repo.get_membership(session, org.id, user.id)
    if membership is None:
        team_id = invite.team_id
        if team_id is not None:
            team = await orgs_repo.get_team(session, org.id, team_id)
            if team is None:
                team_id = None
        membership = await orgs_repo.add_membership(
            session,
            org.id,
            user.id,
            role=Role(invite.role),
            team_id=team_id,
        )
        events.tell_organization(session, org.id, "member", user.id)

    session_token, expires_at = await auth.create_session_for_user(session, user.id)
    return session_token, expires_at, user, org, membership
