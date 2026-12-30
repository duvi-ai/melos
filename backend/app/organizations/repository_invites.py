from datetime import timedelta
from uuid import UUID

from sqlalchemy import delete, func, select, text, tuple_, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.organizations.models import Invite, Organization, Role
from app.users.models import User


async def upsert_pending_invite(
    session: AsyncSession,
    organization_id: UUID,
    *,
    email: str,
    role: Role,
    team_id: UUID | None,
    invited_by: UUID,
) -> Invite:
    statement = insert(Invite).values(
        organization_id=organization_id,
        email=email,
        role=role.value,
        team_id=team_id,
        invited_by=invited_by,
        token_hash=None,
        expires_at=None,
    )
    statement = statement.on_conflict_do_update(
        index_elements=["organization_id", "email"],
        index_where=text("accepted_at IS NULL"),
        set_={
            "role": statement.excluded.role,
            "team_id": statement.excluded.team_id,
            "invited_by": statement.excluded.invited_by,
            "token_hash": None,
            "expires_at": None,
            "updated_at": func.now(),
        },
    ).returning(Invite)
    result = await session.execute(statement)
    return result.scalar_one()


async def get_invite(
    session: AsyncSession, organization_id: UUID, invite_id: UUID
) -> Invite | None:
    return await session.scalar(
        select(Invite).where(Invite.organization_id == organization_id, Invite.id == invite_id)
    )


async def list_pending(
    session: AsyncSession, organization_id: UUID, *, cursor: Invite | None, limit: int
) -> list[Invite]:
    conditions = [Invite.organization_id == organization_id, Invite.accepted_at.is_(None)]
    if cursor is not None:
        conditions.append(
            tuple_(Invite.created_at, Invite.id) < tuple_(cursor.created_at, cursor.id)
        )
    result = await session.scalars(
        select(Invite)
        .where(*conditions)
        .order_by(Invite.created_at.desc(), Invite.id.desc())
        .limit(limit + 1)
    )
    return list(result.all())


async def delete_invite(session: AsyncSession, organization_id: UUID, invite_id: UUID) -> bool:
    result = await session.execute(
        delete(Invite)
        .where(
            Invite.organization_id == organization_id,
            Invite.id == invite_id,
            Invite.accepted_at.is_(None),
        )
        .returning(Invite.id)
    )
    return result.scalar_one_or_none() is not None


async def get_invite_for_mail(
    session: AsyncSession,
    organization_id: UUID,
    invite_id: UUID,
) -> tuple[Invite, Organization, User | None] | None:
    result = await session.execute(
        select(Invite, Organization, User)
        .join(Organization, Organization.id == Invite.organization_id)
        .outerjoin(User, User.id == Invite.invited_by)
        .where(
            Invite.organization_id == organization_id,
            Invite.id == invite_id,
            Invite.accepted_at.is_(None),
        )
    )
    row = result.one_or_none()
    if row is None:
        return None
    return row[0], row[1], row[2]


async def set_invite_token(
    session: AsyncSession,
    organization_id: UUID,
    invite_id: UUID,
    *,
    token_hash: str,
    days_valid: int,
) -> Invite | None:
    result = await session.execute(
        update(Invite)
        .where(
            Invite.organization_id == organization_id,
            Invite.id == invite_id,
            Invite.accepted_at.is_(None),
        )
        .values(
            token_hash=token_hash,
            expires_at=func.now() + timedelta(days=days_valid),
            updated_at=func.now(),
        )
        .returning(Invite)
    )
    return result.scalar_one_or_none()


async def look_up_by_token_hash(
    session: AsyncSession,
    token_hash: str,
) -> tuple[Invite, Organization, User | None] | None:
    result = await session.execute(
        select(Invite, Organization, User)
        .join(Organization, Organization.id == Invite.organization_id)
        .outerjoin(User, User.id == Invite.invited_by)
        .where(
            Invite.token_hash == token_hash,
            Invite.accepted_at.is_(None),
            Invite.expires_at > func.now(),
        )
    )
    row = result.one_or_none()
    if row is None:
        return None
    return row[0], row[1], row[2]


async def consume_invite(session: AsyncSession, token_hash: str) -> Invite | None:
    result = await session.execute(
        update(Invite)
        .where(
            Invite.token_hash == token_hash,
            Invite.accepted_at.is_(None),
            Invite.expires_at > func.now(),
        )
        .values(accepted_at=func.now(), updated_at=func.now())
        .returning(Invite)
    )
    return result.scalar_one_or_none()
