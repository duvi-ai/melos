from uuid import UUID, uuid4

from sqlalchemy import func, or_, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.oauth.models import Connection
from app.organizations.models import Membership


async def insert_connection(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    name: str,
    key_hash: str,
) -> Connection:
    row = Connection(
        id=uuid4(),
        organization_id=organization_id,
        user_id=user_id,
        name=name,
        key_hash=key_hash,
    )
    session.add(row)
    await session.flush()
    return row


async def list_for_member(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
) -> list[Connection]:
    result = await session.execute(
        select(Connection)
        .where(
            Connection.organization_id == organization_id,
            Connection.user_id == user_id,
            Connection.removed_at.is_(None),
        )
        .order_by(Connection.created_at.desc(), Connection.id.desc())
    )
    return list(result.scalars().all())


async def get_for_member(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    connection_id: UUID,
) -> Connection | None:
    result = await session.execute(
        select(Connection).where(
            Connection.organization_id == organization_id,
            Connection.user_id == user_id,
            Connection.id == connection_id,
            Connection.removed_at.is_(None),
        )
    )
    return result.scalar_one_or_none()


async def get_active_by_key_hash_everywhere(
    session: AsyncSession,
    key_hash: str,
) -> Connection | None:
    result = await session.execute(
        select(Connection)
        .join(
            Membership,
            (Membership.organization_id == Connection.organization_id)
            & (Membership.user_id == Connection.user_id),
        )
        .where(
            Connection.key_hash == key_hash,
            Connection.removed_at.is_(None),
        )
    )
    return result.scalar_one_or_none()


async def get_active_by_id_everywhere(
    session: AsyncSession,
    connection_id: UUID,
) -> Connection | None:
    result = await session.execute(
        select(Connection)
        .join(
            Membership,
            (Membership.organization_id == Connection.organization_id)
            & (Membership.user_id == Connection.user_id),
        )
        .where(
            Connection.id == connection_id,
            Connection.removed_at.is_(None),
        )
    )
    return result.scalar_one_or_none()


async def touch_connection(
    session: AsyncSession,
    organization_id: UUID,
    connection_id: UUID,
) -> None:
    await session.execute(
        update(Connection)
        .where(
            Connection.organization_id == organization_id,
            Connection.id == connection_id,
            or_(
                Connection.last_used_at.is_(None),
                Connection.last_used_at < func.now() - text("interval '1 minute'"),
            ),
        )
        .values(last_used_at=func.now(), updated_at=func.now())
    )


async def rename_connection(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    connection_id: UUID,
    name: str,
) -> Connection | None:
    result = await session.execute(
        update(Connection)
        .where(
            Connection.organization_id == organization_id,
            Connection.user_id == user_id,
            Connection.id == connection_id,
            Connection.removed_at.is_(None),
        )
        .values(name=name, updated_at=func.now())
        .returning(Connection)
    )
    return result.scalar_one_or_none()


async def remove_connection(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    connection_id: UUID,
) -> bool:
    result = await session.execute(
        update(Connection)
        .where(
            Connection.organization_id == organization_id,
            Connection.user_id == user_id,
            Connection.id == connection_id,
            Connection.removed_at.is_(None),
        )
        .values(removed_at=func.now(), updated_at=func.now())
        .returning(Connection.id)
    )
    return result.scalar_one_or_none() is not None
