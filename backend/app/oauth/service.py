import secrets
from uuid import UUID

from app.auth.service import hash_token
from app.database import AsyncSession
from app.errors import AppError
from app.oauth import repository as oauth_repo
from app.oauth.models import Connection

KEY_PREFIX = "melos_"


def _found(connection: Connection | None) -> Connection:
    if connection is None:
        raise AppError("CONNECTION_NOT_FOUND", "Connection not found", 404)
    return connection


async def create_key(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    name: str,
) -> tuple[Connection, str]:
    key = f"{KEY_PREFIX}{secrets.token_urlsafe(32)}"
    connection = await oauth_repo.insert_connection(
        session,
        organization_id,
        user_id,
        name=name,
        key_hash=hash_token(key),
    )
    return connection, key


async def list_connections(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
) -> list[Connection]:
    return await oauth_repo.list_connections(session, organization_id, user_id)


async def rename_connection(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    connection_id: UUID,
    name: str,
) -> Connection:
    return _found(
        await oauth_repo.rename_connection(session, organization_id, user_id, connection_id, name)
    )


async def remove_connection(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    connection_id: UUID,
) -> None:
    if not await oauth_repo.remove_connection(session, organization_id, user_id, connection_id):
        raise AppError("CONNECTION_NOT_FOUND", "Connection not found", 404)


async def use_token(session: AsyncSession, token: str) -> Connection | None:
    connection = await oauth_repo.get_by_key_hash_everywhere(session, hash_token(token))
    if connection is not None:
        await oauth_repo.touch_connection(session, connection.id)
    return connection


async def get_connection(session: AsyncSession, connection_id: UUID) -> Connection:
    return _found(await oauth_repo.get_by_id_everywhere(session, connection_id))
