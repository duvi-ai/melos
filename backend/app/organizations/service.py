from datetime import date, datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from app.auth import service as auth
from app.clients import embeddings
from app.clients.embeddings import Vector
from app.database import AsyncSession
from app.errors import AppError
from app.events import service as events
from app.jobs import service as jobs
from app.organizations import repository as orgs_repo
from app.organizations.models import ROLE_ORDER, Membership, Organization, Role, Team
from app.paging import check_cursor, cut_page
from app.posts.service import posts
from app.users import service as users
from app.users.models import User

ROLE_NAMES = {
    Role.MEMBER: "a member",
    Role.LEAD: "a team lead, an admin or the owner",
    Role.ADMIN: "an admin or the owner",
    Role.OWNER: "the owner",
}


def has_role(member: Membership, least: Role) -> bool:
    return ROLE_ORDER[Role(member.role)] >= ROLE_ORDER[least]


def check_role_grant(actor_role: Role, target_role: Role) -> None:
    if actor_role is Role.OWNER:
        return
    if actor_role is Role.ADMIN and target_role in {Role.MEMBER, Role.LEAD}:
        return
    raise AppError("FORBIDDEN", "Your role cannot grant that role", 403)


def check_can_manage_member(actor_role: Role, existing_role: Role) -> None:
    if actor_role is Role.OWNER:
        return
    if actor_role is Role.ADMIN and existing_role in {Role.MEMBER, Role.LEAD}:
        return
    raise AppError("FORBIDDEN", "Your role cannot change this member", 403)


async def list_for_user(
    session: AsyncSession,
    user_id: UUID,
) -> list[tuple[Organization, Membership]]:
    return await orgs_repo.list_for_user(session, user_id)


async def get_member(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
) -> Membership:
    membership = await orgs_repo.get_membership(session, organization_id, user_id)
    if membership is None:
        raise AppError("ORGANIZATION_NOT_FOUND", "Organization not found", 404)
    return membership


async def require_role(
    session: AsyncSession, organization_id: UUID, user_id: UUID, least: Role
) -> Membership:
    member = await get_member(session, organization_id, user_id)
    if not has_role(member, least):
        raise AppError("FORBIDDEN", f"Only {ROLE_NAMES[least]} can do this", 403)
    return member


async def lock_member(session: AsyncSession, organization_id: UUID, user_id: UUID) -> None:
    if await orgs_repo.lock_membership(session, organization_id, user_id) is None:
        raise AppError("ORGANIZATION_NOT_FOUND", "Organization not found", 404)


async def create_organization(
    session: AsyncSession,
    user: User,
    *,
    name: str,
    time_zone: str = "UTC",
) -> tuple[Organization, Membership]:
    org = await orgs_repo.create_organization(session, name=name, time_zone=time_zone)
    membership = await orgs_repo.add_membership(session, org.id, user.id, role=Role.OWNER)
    return org, membership


async def create_owner_with_org(
    session: AsyncSession,
    email: str,
    organization_name: str,
) -> str:
    user = await users.create_if_missing(session, email)
    existing = await orgs_repo.list_for_user(session, user.id)
    if not any(org.name == organization_name for org, _ in existing):
        await create_organization(session, user, name=organization_name)
    return await auth.create_link_for_user(session, user.email)


async def get_organization(session: AsyncSession, organization_id: UUID) -> Organization:
    org = await orgs_repo.get_organization(session, organization_id)
    if org is None:
        raise AppError("ORGANIZATION_NOT_FOUND", "Organization not found", 404)
    return org


async def get_time_zone(session: AsyncSession, organization_id: UUID) -> ZoneInfo:
    return ZoneInfo((await get_organization(session, organization_id)).time_zone)


async def read_days(
    session: AsyncSession, organization_id: UUID, from_day: date | None, to_day: date | None
) -> tuple[datetime | None, datetime | None]:
    if from_day and to_day and from_day > to_day:
        raise AppError("VALIDATION_FAILED", "The first day is after the last", 422)
    zone = await get_time_zone(session, organization_id)
    return (
        datetime.combine(from_day, time.min, zone) if from_day else None,
        datetime.combine(to_day + timedelta(days=1), time.min, zone) if to_day else None,
    )


async def update_organization(
    session: AsyncSession,
    organization_id: UUID,
    *,
    changes: dict[str, object],
) -> Organization:
    cleaned = {key: value for key, value in changes.items() if value is not None}
    org = await orgs_repo.update_organization(session, organization_id, changes=cleaned)
    if org is None:
        raise AppError("ORGANIZATION_NOT_FOUND", "Organization not found", 404)
    return org


async def delete_organization(
    session: AsyncSession,
    organization_id: UUID,
    *,
    confirm_name: str,
) -> None:
    org = await orgs_repo.lock_organization(session, organization_id)
    if org is None:
        raise AppError("ORGANIZATION_NOT_FOUND", "Organization not found", 404)
    if confirm_name != org.name:
        raise AppError("FORBIDDEN", "Type the organization name to delete it", 403)
    await orgs_repo.delete_organization(session, organization_id)


async def list_members(
    session: AsyncSession,
    organization_id: UUID,
    *,
    query: str | None,
    team_id: UUID | None,
    offset_id: UUID | None,
    limit: int,
) -> tuple[list[tuple[Membership, User]], bool, UUID | None]:
    cursor = None
    if offset_id is not None:
        cursor = check_cursor(await orgs_repo.get_membership(session, organization_id, offset_id))
    rows = await orgs_repo.list_members(
        session,
        organization_id,
        query=query,
        team_id=team_id,
        cursor=cursor,
        limit=limit,
    )
    return cut_page(rows, limit, lambda row: row[0].user_id)


async def update_member(
    session: AsyncSession,
    organization_id: UUID,
    *,
    actor: Membership,
    target_user_id: UUID,
    changes: dict[str, object],
) -> tuple[Membership, User]:
    actor_role = Role(actor.role)
    is_self = actor.user_id == target_user_id
    wants_role = "role" in changes and changes["role"] is not None
    wants_team = "team_id" in changes

    if is_self and wants_role:
        raise AppError("OWN_ROLE", "Nobody changes their own role", 409)

    if not is_self and ROLE_ORDER[actor_role] < ROLE_ORDER[Role.ADMIN]:
        raise AppError("FORBIDDEN", "Your role cannot change other members", 403)

    if is_self and wants_team and ROLE_ORDER[actor_role] < ROLE_ORDER[Role.ADMIN]:
        raise AppError("FORBIDDEN", "Your role cannot change your team", 403)

    if wants_role:
        await orgs_repo.lock_organization(session, organization_id)

    target = await orgs_repo.get_membership(session, organization_id, target_user_id)
    if target is None:
        raise AppError("MEMBER_NOT_FOUND", "Member not found", 404)

    existing_role = Role(target.role)
    if not is_self:
        check_can_manage_member(actor_role, existing_role)

    update_fields: dict[str, object] = {}
    if wants_role:
        new_role = Role(str(changes["role"]))
        check_role_grant(actor_role, new_role)
        if existing_role is Role.OWNER and new_role is not Role.OWNER:
            owners = await orgs_repo.count_owners(session, organization_id)
            if owners <= 1:
                raise AppError("LAST_OWNER", "There must always be at least one owner", 409)
        update_fields["role"] = new_role.value

    if wants_team:
        team_id = changes["team_id"]
        if team_id is not None:
            if not isinstance(team_id, UUID):
                raise AppError("VALIDATION_FAILED", "team_id must be a UUID", 422)
            team = await orgs_repo.get_team(session, organization_id, team_id)
            if team is None:
                raise AppError("TEAM_NOT_FOUND", "Team not found", 404)
        update_fields["team_id"] = team_id

    if "job_title" in changes and changes["job_title"] is not None:
        update_fields["job_title"] = str(changes["job_title"])

    updated = await orgs_repo.update_membership(
        session,
        organization_id,
        target_user_id,
        changes=update_fields,
    )
    if updated is None:
        raise AppError("MEMBER_NOT_FOUND", "Member not found", 404)
    events.tell_organization(session, organization_id, "member", target_user_id)
    return updated


async def update_profile(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    changes: dict[str, object],
) -> Membership:
    cleaned = {key: value for key, value in changes.items() if value is not None}
    updated = await orgs_repo.update_membership(session, organization_id, user_id, changes=cleaned)
    if updated is None:
        raise AppError("ORGANIZATION_NOT_FOUND", "Organization not found", 404)
    if "job_title" in cleaned:
        events.tell_organization(session, organization_id, "member", user_id)
    return updated[0]


async def open_bell(session: AsyncSession, organization_id: UUID, user_id: UUID) -> None:
    await orgs_repo.mark_bell_opened(session, organization_id, user_id)


async def open_chat(session: AsyncSession, organization_id: UUID, user_id: UUID) -> None:
    await orgs_repo.mark_chat_opened(session, organization_id, user_id)


async def get_chat_summary(
    session: AsyncSession, organization_id: UUID, user_id: UUID
) -> tuple[str, UUID | None]:
    found = await orgs_repo.get_chat_summary(session, organization_id, user_id)
    if found is None:
        raise AppError("ORGANIZATION_NOT_FOUND", "Organization not found", 404)
    return found


async def save_chat_summary(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    summary: str,
    until: UUID,
    replaces: UUID | None,
) -> bool:
    return await orgs_repo.save_chat_summary(
        session, organization_id, user_id, summary=summary, until=until, replaces=replaces
    )


async def remove_member(
    session: AsyncSession,
    organization_id: UUID,
    *,
    actor: Membership,
    target_user_id: UUID,
) -> None:
    actor_role = Role(actor.role)
    is_self = actor.user_id == target_user_id
    if not is_self and ROLE_ORDER[actor_role] < ROLE_ORDER[Role.ADMIN]:
        raise AppError("FORBIDDEN", "Your role cannot remove members", 403)

    await orgs_repo.lock_organization(session, organization_id)
    target = await orgs_repo.get_membership(session, organization_id, target_user_id)
    if target is None:
        raise AppError("MEMBER_NOT_FOUND", "Member not found", 404)

    existing_role = Role(target.role)
    if not is_self:
        check_can_manage_member(actor_role, existing_role)

    if existing_role is Role.OWNER:
        owners = await orgs_repo.count_owners(session, organization_id)
        if owners <= 1:
            raise AppError("LAST_OWNER", "There must always be at least one owner", 409)

    await orgs_repo.delete_membership(session, organization_id, target_user_id)
    await posts.delete_drafts(session, organization_id, target_user_id)
    await jobs.delete_waiting_for_member(session, organization_id, target_user_id)
    events.tell_organization(session, organization_id, "member", target_user_id)
    if await orgs_repo.count_memberships_for_user(session, target_user_id) == 0:
        await auth.end_user_sessions(session, target_user_id)


async def list_teams(session: AsyncSession, organization_id: UUID) -> list[tuple[Team, int]]:
    return await orgs_repo.list_teams(session, organization_id)


async def create_team(session: AsyncSession, organization_id: UUID, name: str) -> Team:
    return await orgs_repo.create_team(session, organization_id, name)


async def update_team(
    session: AsyncSession,
    organization_id: UUID,
    team_id: UUID,
    name: str,
) -> Team:
    team = await orgs_repo.update_team(session, organization_id, team_id, name)
    if team is None:
        raise AppError("TEAM_NOT_FOUND", "Team not found", 404)
    return team


async def delete_team(session: AsyncSession, organization_id: UUID, team_id: UUID) -> None:
    deleted = await orgs_repo.delete_team(session, organization_id, team_id)
    if not deleted:
        raise AppError("TEAM_NOT_FOUND", "Team not found", 404)


async def move_average(
    session: AsyncSession, organization_id: UUID, vector: Vector, step: int
) -> None:
    found = await orgs_repo.lock_average(session, organization_id)
    if found is None:
        return
    average, count = embeddings.move_average(*found, vector, step)
    await orgs_repo.save_average(session, organization_id, average=average, count=count)


async def forget_averages(session: AsyncSession) -> None:
    await orgs_repo.forget_averages_everywhere(session)


async def list_writers(session: AsyncSession) -> list[tuple[UUID, UUID, str]]:
    return await orgs_repo.list_writers_everywhere(session)
