from uuid import UUID

from sqlalchemy import delete, func, or_, select, tuple_, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.organizations.models import Membership, Organization, Role, Team
from app.users.models import User


async def create_organization(
    session: AsyncSession,
    *,
    name: str,
    time_zone: str,
) -> Organization:
    org = Organization(name=name, time_zone=time_zone)
    session.add(org)
    await session.flush()
    return org


async def get_organization(session: AsyncSession, organization_id: UUID) -> Organization | None:
    result = await session.execute(select(Organization).where(Organization.id == organization_id))
    return result.scalar_one_or_none()


async def lock_organization(session: AsyncSession, organization_id: UUID) -> Organization | None:
    result = await session.execute(
        select(Organization).where(Organization.id == organization_id).with_for_update()
    )
    return result.scalar_one_or_none()


async def update_organization(
    session: AsyncSession,
    organization_id: UUID,
    *,
    changes: dict[str, object],
) -> Organization | None:
    if not changes:
        return await get_organization(session, organization_id)
    values = {**changes, "updated_at": func.now()}
    result = await session.execute(
        update(Organization)
        .where(Organization.id == organization_id)
        .values(**values)
        .returning(Organization)
    )
    return result.scalar_one_or_none()


async def delete_organization(session: AsyncSession, organization_id: UUID) -> bool:
    result = await session.execute(
        delete(Organization).where(Organization.id == organization_id).returning(Organization.id)
    )
    return result.scalar_one_or_none() is not None


async def list_for_user(
    session: AsyncSession,
    user_id: UUID,
) -> list[tuple[Organization, Membership]]:
    result = await session.execute(
        select(Organization, Membership)
        .join(Membership, Membership.organization_id == Organization.id)
        .where(Membership.user_id == user_id)
        .order_by(Organization.name, Organization.id)
    )
    return [(row[0], row[1]) for row in result.all()]


async def get_membership(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
) -> Membership | None:
    result = await session.execute(
        select(Membership).where(
            Membership.organization_id == organization_id,
            Membership.user_id == user_id,
        )
    )
    return result.scalar_one_or_none()


async def lock_membership(
    session: AsyncSession, organization_id: UUID, user_id: UUID
) -> Membership | None:
    result = await session.execute(
        select(Membership)
        .where(Membership.organization_id == organization_id, Membership.user_id == user_id)
        .with_for_update(key_share=True)
    )
    return result.scalar_one_or_none()


async def add_membership(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    role: Role,
    team_id: UUID | None = None,
    job_title: str = "",
) -> Membership:
    membership = Membership(
        organization_id=organization_id,
        user_id=user_id,
        role=role.value,
        team_id=team_id,
        job_title=job_title,
    )
    session.add(membership)
    await session.flush()
    return membership


async def count_owners(session: AsyncSession, organization_id: UUID) -> int:
    result = await session.execute(
        select(func.count())
        .select_from(Membership)
        .where(Membership.organization_id == organization_id, Membership.role == Role.OWNER.value)
    )
    return int(result.scalar_one())


async def count_memberships_for_user(session: AsyncSession, user_id: UUID) -> int:
    result = await session.execute(
        select(func.count()).select_from(Membership).where(Membership.user_id == user_id)
    )
    return int(result.scalar_one())


async def update_membership(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    changes: dict[str, object],
) -> tuple[Membership, User] | None:
    if changes:
        values = {**changes, "updated_at": func.now()}
        await session.execute(
            update(Membership)
            .where(Membership.organization_id == organization_id, Membership.user_id == user_id)
            .values(**values)
        )
    result = await session.execute(
        select(Membership, User)
        .join(User, User.id == Membership.user_id)
        .where(Membership.organization_id == organization_id, Membership.user_id == user_id)
    )
    row = result.one_or_none()
    if row is None:
        return None
    return row[0], row[1]


async def mark_bell_opened(session: AsyncSession, organization_id: UUID, user_id: UUID) -> None:
    await session.execute(
        update(Membership)
        .where(Membership.organization_id == organization_id, Membership.user_id == user_id)
        .values(bell_opened_at=func.now())
    )


async def mark_chat_opened(session: AsyncSession, organization_id: UUID, user_id: UUID) -> None:
    await session.execute(
        update(Membership)
        .where(Membership.organization_id == organization_id, Membership.user_id == user_id)
        .values(chat_opened_at=func.now())
    )


async def get_chat_summary(
    session: AsyncSession, organization_id: UUID, user_id: UUID
) -> tuple[str, UUID | None] | None:
    result = await session.execute(
        select(Membership.chat_summary, Membership.chat_summary_until).where(
            Membership.organization_id == organization_id, Membership.user_id == user_id
        )
    )
    row = result.one_or_none()
    return (row[0], row[1]) if row else None


async def save_chat_summary(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    summary: str,
    until: UUID,
    replaces: UUID | None,
) -> bool:
    saved = await session.scalar(
        update(Membership)
        .where(
            Membership.organization_id == organization_id,
            Membership.user_id == user_id,
            Membership.chat_summary_until.is_not_distinct_from(replaces),
        )
        .values(chat_summary=summary, chat_summary_until=until)
        .returning(Membership.id)
    )
    return saved is not None


async def delete_membership(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
) -> bool:
    result = await session.execute(
        delete(Membership)
        .where(Membership.organization_id == organization_id, Membership.user_id == user_id)
        .returning(Membership.id)
    )
    return result.scalar_one_or_none() is not None


async def list_members(
    session: AsyncSession,
    organization_id: UUID,
    *,
    query: str | None,
    team_id: UUID | None,
    cursor: Membership | None,
    limit: int,
) -> list[tuple[Membership, User]]:
    filters = [Membership.organization_id == organization_id]
    if team_id is not None:
        filters.append(Membership.team_id == team_id)
    if query:
        filters.append(
            or_(
                User.name.icontains(query, autoescape=True),
                User.email.icontains(query, autoescape=True),
            )
        )
    if cursor is not None:
        filters.append(
            tuple_(Membership.created_at, Membership.user_id)
            < tuple_(cursor.created_at, cursor.user_id)
        )
    result = await session.execute(
        select(Membership, User)
        .join(User, User.id == Membership.user_id)
        .where(*filters)
        .order_by(Membership.created_at.desc(), Membership.user_id.desc())
        .limit(limit + 1)
    )
    return [(row[0], row[1]) for row in result.all()]


async def list_teams(session: AsyncSession, organization_id: UUID) -> list[tuple[Team, int]]:
    result = await session.execute(
        select(Team, func.count(Membership.id))
        .outerjoin(Membership, Membership.team_id == Team.id)
        .where(Team.organization_id == organization_id)
        .group_by(Team.id)
        .order_by(Team.name, Team.id)
    )
    return [(row[0], row[1]) for row in result.all()]


async def get_team(session: AsyncSession, organization_id: UUID, team_id: UUID) -> Team | None:
    result = await session.execute(
        select(Team).where(Team.organization_id == organization_id, Team.id == team_id)
    )
    return result.scalar_one_or_none()


async def create_team(session: AsyncSession, organization_id: UUID, name: str) -> Team:
    team = Team(organization_id=organization_id, name=name)
    session.add(team)
    await session.flush()
    return team


async def update_team(
    session: AsyncSession,
    organization_id: UUID,
    team_id: UUID,
    name: str,
) -> Team | None:
    result = await session.execute(
        update(Team)
        .where(Team.organization_id == organization_id, Team.id == team_id)
        .values(name=name, updated_at=func.now())
        .returning(Team)
    )
    return result.scalar_one_or_none()


async def delete_team(session: AsyncSession, organization_id: UUID, team_id: UUID) -> bool:
    result = await session.execute(
        delete(Team)
        .where(Team.organization_id == organization_id, Team.id == team_id)
        .returning(Team.id)
    )
    return result.scalar_one_or_none() is not None


async def lock_average(
    session: AsyncSession, organization_id: UUID
) -> tuple[list[float] | None, int] | None:
    result = await session.execute(
        select(Organization.embedding_average, Organization.embedding_count)
        .where(Organization.id == organization_id)
        .with_for_update(key_share=True)
    )
    row = result.one_or_none()
    return (row[0], row[1]) if row else None


async def save_average(
    session: AsyncSession,
    organization_id: UUID,
    *,
    average: list[float] | None,
    count: int,
) -> None:
    await session.execute(
        update(Organization)
        .where(Organization.id == organization_id)
        .values(
            embedding_average=average, embedding_count=count, updated_at=Organization.updated_at
        )
    )


async def forget_averages_everywhere(session: AsyncSession) -> None:
    await session.execute(
        update(Organization)
        .where(Organization.embedding_count > 0)
        .values(embedding_average=None, embedding_count=0, updated_at=Organization.updated_at)
    )


async def list_writers_everywhere(session: AsyncSession) -> list[tuple[UUID, UUID, str]]:
    result = await session.execute(
        select(Membership.organization_id, Membership.user_id, User.time_zone)
        .join(User, User.id == Membership.user_id)
        .where(Membership.writes_posts.is_(True))
    )
    return [(row[0], row[1], row[2]) for row in result.all()]
