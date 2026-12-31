from collections.abc import Collection
from datetime import timedelta
from uuid import UUID

from sqlalchemy import ColumnElement, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.oauth.models import Connection

TOUCH_AFTER = timedelta(minutes=1)


def _own(
    organization_id: UUID,
    user_id: UUID,
    connection_id: UUID,
) -> tuple[ColumnElement[bool], ...]:
    return (
        Connection.organization_id == organization_id,
        Connection.user_id == user_id,
        Connection.id == connection_id,
        Connection.removed_at.is_(None),
    )


async def insert_connection(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    name: str,
    key_hash: str | None = None,
    client_id: str | None = None,
) -> Connection:
    connection = Connection(
        organization_id=organization_id,
        user_id=user_id,
        name=name,
        key_hash=key_hash,
        client_id=client_id,
    )
    session.add(connection)
    await session.flush()
    return connection


async def list_connections(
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


async def list_names(
    session: AsyncSession,
    organization_id: UUID,
    user_ids: Collection[UUID],
) -> list[tuple[UUID, str]]:
    result = await session.execute(
        select(Connection.user_id, Connection.name)
        .where(
            Connection.organization_id == organization_id,
            Connection.user_id.in_(user_ids),
            Connection.removed_at.is_(None),
        )
        .group_by(Connection.user_id, Connection.name)
        .order_by(func.min(Connection.created_at), Connection.name)
    )
    return [(user_id, name) for user_id, name in result]


async def rename_connection(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    connection_id: UUID,
    name: str,
) -> Connection | None:
    result = await session.execute(
        update(Connection)
        .where(*_own(organization_id, user_id, connection_id))
        .values(name=name)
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
        .where(*_own(organization_id, user_id, connection_id))
        .values(removed_at=func.now())
        .returning(Connection.id)
    )
    return result.scalar_one_or_none() is not None


async def end_connection_everywhere(
    session: AsyncSession,
    connection_id: UUID,
) -> Connection | None:
    result = await session.execute(
        update(Connection)
        .where(Connection.id == connection_id, Connection.removed_at.is_(None))
        .values(removed_at=func.now())
        .returning(Connection)
    )
    return result.scalar_one_or_none()


async def get_by_key_hash_everywhere(session: AsyncSession, key_hash: str) -> Connection | None:
    result = await session.execute(
        select(Connection).where(
            Connection.key_hash == key_hash,
            Connection.removed_at.is_(None),
        )
    )
    return result.scalar_one_or_none()


async def get_by_id_everywhere(session: AsyncSession, connection_id: UUID) -> Connection | None:
    result = await session.execute(
        select(Connection).where(Connection.id == connection_id, Connection.removed_at.is_(None))
    )
    return result.scalar_one_or_none()


async def touch_connection(session: AsyncSession, connection_id: UUID) -> None:
    await session.execute(
        update(Connection)
        .where(
            Connection.id == connection_id,
            or_(
                Connection.last_used_at.is_(None),
                Connection.last_used_at < func.now() - TOUCH_AFTER,
            ),
        )
        .values(last_used_at=func.now())
    )
