import secrets
from uuid import UUID

from app.auth import service as auth
from app.database import AsyncSession
from app.errors import AppError
from app.oauth import repository as oauth_repo
from app.oauth.models import Connection

KEY_PREFIX = "melos_"


def generate_personal_key() -> str:
    return f"{KEY_PREFIX}{secrets.token_urlsafe(32)}"


async def create_personal_key(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    name: str,
) -> tuple[Connection, str]:
    raw_key = generate_personal_key()
    connection = await oauth_repo.insert_connection(
        session,
        organization_id,
        user_id,
        name=name,
        key_hash=auth.hash_token(raw_key),
    )
    return connection, raw_key


async def list_for_member(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
) -> list[Connection]:
    return await oauth_repo.list_for_member(session, organization_id, user_id)


async def rename_connection(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    connection_id: UUID,
    *,
    name: str,
) -> Connection:
    updated = await oauth_repo.rename_connection(
        session,
        organization_id,
        user_id,
        connection_id,
        name,
    )
    if updated is None:
        raise AppError("CONNECTION_NOT_FOUND", "Connection not found", 404)
    return updated


async def remove_connection(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    connection_id: UUID,
) -> None:
    removed = await oauth_repo.remove_connection(
        session,
        organization_id,
        user_id,
        connection_id,
    )
    if not removed:
        raise AppError("CONNECTION_NOT_FOUND", "Connection not found", 404)


async def verify_personal_key(
    session: AsyncSession,
    raw_key: str,
) -> Connection | None:
    if not raw_key.startswith(KEY_PREFIX):
        return None
    connection = await oauth_repo.get_active_by_key_hash_everywhere(
        session,
        auth.hash_token(raw_key),
    )
    if connection is None:
        return None
    await oauth_repo.touch_connection(session, connection.organization_id, connection.id)
    return connection


async def get_active_connection(
    session: AsyncSession,
    connection_id: UUID,
) -> Connection:
    connection = await oauth_repo.get_active_by_id_everywhere(session, connection_id)
    if connection is None:
        raise AppError("UNAUTHORIZED", "Connection is no longer active", 401)
    return connection
