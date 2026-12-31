import secrets
from collections import defaultdict
from collections.abc import Collection
from datetime import datetime
from typing import NamedTuple
from uuid import UUID

from app.auth.service import hash_token
from app.config import get_settings
from app.database import AsyncSession
from app.errors import AppError
from app.events import service as events
from app.oauth import repository as connections_repo
from app.oauth import repository_oauth as oauth_repo
from app.oauth.models import Connection

KEY_PREFIX = "melos_"
SCOPE = "updates"


class UsedToken(NamedTuple):
    connection: Connection
    resource: str
    expires_at: datetime | None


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
    connection = await connections_repo.insert_connection(
        session,
        organization_id,
        user_id,
        name=name,
        key_hash=hash_token(key),
    )
    events.tell_organization(session, organization_id, "member", user_id)
    return connection, key


async def list_connections(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
) -> list[Connection]:
    return await connections_repo.list_connections(session, organization_id, user_id)


async def list_names(
    session: AsyncSession,
    organization_id: UUID,
    user_ids: Collection[UUID],
) -> dict[UUID, list[str]]:
    names: defaultdict[UUID, list[str]] = defaultdict(list)
    for user_id, name in await connections_repo.list_names(session, organization_id, user_ids):
        names[user_id].append(name)
    return names


async def rename_connection(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    connection_id: UUID,
    name: str,
) -> Connection:
    connection = _found(
        await connections_repo.rename_connection(
            session, organization_id, user_id, connection_id, name
        )
    )
    events.tell_organization(session, organization_id, "member", user_id)
    return connection


async def remove_connection(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    connection_id: UUID,
) -> None:
    if not await connections_repo.remove_connection(
        session, organization_id, user_id, connection_id
    ):
        raise AppError("CONNECTION_NOT_FOUND", "Connection not found", 404)
    events.tell_organization(session, organization_id, "member", user_id)


async def _find_token(session: AsyncSession, token: str) -> UsedToken | None:
    if token.startswith(KEY_PREFIX):
        connection = await connections_repo.get_by_key_hash_everywhere(session, hash_token(token))
        return UsedToken(connection, get_settings().mcp_url, None) if connection else None
    found = await oauth_repo.get_by_access_hash(session, hash_token(token))
    return UsedToken(found[0], found[1].resource, found[1].expires_at) if found else None


async def use_token(session: AsyncSession, token: str) -> UsedToken | None:
    used = await _find_token(session, token)
    if used is not None:
        await connections_repo.touch_connection(session, used.connection.id)
    return used


async def get_connection(session: AsyncSession, connection_id: UUID) -> Connection:
    return _found(await connections_repo.get_by_id_everywhere(session, connection_id))
