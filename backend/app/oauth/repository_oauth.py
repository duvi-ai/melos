from datetime import timedelta
from uuid import UUID, uuid4

from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.oauth.models import Connection, OAuthClient, OAuthCode, OAuthRequest, OAuthTokenRow
from app.organizations.models import Membership


async def get_fresh_client(
    session: AsyncSession,
    client_id: str,
    *,
    max_age_hours: int,
) -> OAuthClient | None:
    result = await session.execute(
        select(OAuthClient).where(
            OAuthClient.client_id == client_id,
            OAuthClient.fetched_at >= func.now() - timedelta(hours=max_age_hours),
        )
    )
    return result.scalar_one_or_none()


async def upsert_client(
    session: AsyncSession,
    *,
    client_id: str,
    name: str,
    redirect_uris: list[str],
) -> OAuthClient:
    statement = (
        insert(OAuthClient)
        .values(
            id=uuid4(),
            client_id=client_id,
            name=name,
            redirect_uris=redirect_uris,
            fetched_at=func.now(),
        )
        .on_conflict_do_update(
            index_elements=["client_id"],
            set_={
                "name": name,
                "redirect_uris": redirect_uris,
                "fetched_at": func.now(),
                "updated_at": func.now(),
            },
        )
        .returning(OAuthClient)
    )
    result = await session.execute(statement)
    return result.scalar_one()


async def get_client_any_age(session: AsyncSession, client_id: str) -> OAuthClient | None:
    result = await session.execute(select(OAuthClient).where(OAuthClient.client_id == client_id))
    return result.scalar_one_or_none()


async def insert_oauth_request(
    session: AsyncSession,
    *,
    id_hash: str,
    client_id: str,
    redirect_uri: str,
    redirect_uri_given: bool,
    state: str | None,
    code_challenge: str,
    resource: str,
    minutes_valid: int,
) -> OAuthRequest:
    created = await session.execute(select(func.now() + timedelta(minutes=minutes_valid)))
    expires_at = created.scalar_one()
    row = OAuthRequest(
        id=uuid4(),
        id_hash=id_hash,
        client_id=client_id,
        redirect_uri=redirect_uri,
        redirect_uri_given=redirect_uri_given,
        state=state,
        code_challenge=code_challenge,
        resource=resource,
        expires_at=expires_at,
    )
    session.add(row)
    await session.flush()
    return row


async def get_active_oauth_request(
    session: AsyncSession,
    id_hash: str,
) -> OAuthRequest | None:
    result = await session.execute(
        select(OAuthRequest).where(
            OAuthRequest.id_hash == id_hash,
            OAuthRequest.used_at.is_(None),
            OAuthRequest.expires_at > func.now(),
        )
    )
    return result.scalar_one_or_none()


async def consume_oauth_request(
    session: AsyncSession,
    id_hash: str,
) -> OAuthRequest | None:
    result = await session.execute(
        update(OAuthRequest)
        .where(
            OAuthRequest.id_hash == id_hash,
            OAuthRequest.used_at.is_(None),
            OAuthRequest.expires_at > func.now(),
        )
        .values(used_at=func.now(), updated_at=func.now())
        .returning(OAuthRequest)
    )
    return result.scalar_one_or_none()


async def insert_oauth_connection(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    name: str,
    client_id: str,
) -> Connection:
    row = Connection(
        id=uuid4(),
        organization_id=organization_id,
        user_id=user_id,
        name=name,
        client_id=client_id,
        key_hash=None,
    )
    session.add(row)
    await session.flush()
    return row


async def insert_oauth_code(
    session: AsyncSession,
    *,
    organization_id: UUID,
    connection_id: UUID,
    code_hash: str,
    client_id: str,
    user_id: UUID,
    redirect_uri: str,
    redirect_uri_given: bool,
    code_challenge: str,
    resource: str,
    seconds_valid: int,
) -> OAuthCode:
    created = await session.execute(select(func.now() + timedelta(seconds=seconds_valid)))
    expires_at = created.scalar_one()
    row = OAuthCode(
        id=uuid4(),
        organization_id=organization_id,
        connection_id=connection_id,
        code_hash=code_hash,
        client_id=client_id,
        user_id=user_id,
        redirect_uri=redirect_uri,
        redirect_uri_given=redirect_uri_given,
        code_challenge=code_challenge,
        resource=resource,
        expires_at=expires_at,
    )
    session.add(row)
    await session.flush()
    return row


async def get_code_by_hash(
    session: AsyncSession,
    code_hash: str,
) -> tuple[OAuthCode, bool] | None:
    result = await session.execute(
        select(OAuthCode, OAuthCode.expires_at <= func.now()).where(
            OAuthCode.code_hash == code_hash
        )
    )
    row = result.one_or_none()
    if row is None:
        return None
    return row[0], bool(row[1])


async def consume_code(
    session: AsyncSession,
    *,
    code_hash: str,
    client_id: str,
) -> OAuthCode | None:
    result = await session.execute(
        update(OAuthCode)
        .where(
            OAuthCode.code_hash == code_hash,
            OAuthCode.client_id == client_id,
            OAuthCode.used_at.is_(None),
            OAuthCode.expires_at > func.now(),
        )
        .values(used_at=func.now(), updated_at=func.now())
        .returning(OAuthCode)
    )
    return result.scalar_one_or_none()


async def insert_oauth_tokens(
    session: AsyncSession,
    *,
    organization_id: UUID,
    connection_id: UUID,
    access_hash: str,
    refresh_hash: str,
    resource: str,
    access_seconds: int,
    refresh_days: int,
) -> OAuthTokenRow:
    bounds = await session.execute(
        select(
            func.now() + timedelta(seconds=access_seconds),
            func.now() + timedelta(days=refresh_days),
        )
    )
    expires_at, refresh_expires_at = bounds.one()
    row = OAuthTokenRow(
        id=uuid4(),
        organization_id=organization_id,
        connection_id=connection_id,
        access_hash=access_hash,
        refresh_hash=refresh_hash,
        resource=resource,
        expires_at=expires_at,
        refresh_expires_at=refresh_expires_at,
    )
    session.add(row)
    await session.flush()
    return row


async def get_refresh_by_hash(
    session: AsyncSession,
    refresh_hash: str,
) -> tuple[OAuthTokenRow, Connection, bool] | None:
    result = await session.execute(
        select(OAuthTokenRow, Connection, OAuthTokenRow.refresh_expires_at <= func.now())
        .join(Connection, Connection.id == OAuthTokenRow.connection_id)
        .where(OAuthTokenRow.refresh_hash == refresh_hash)
    )
    row = result.one_or_none()
    if row is None:
        return None
    return row[0], row[1], bool(row[2])


async def consume_refresh_token(
    session: AsyncSession,
    *,
    refresh_hash: str,
    client_id: str,
) -> tuple[OAuthTokenRow, Connection] | None:
    updated = await session.execute(
        update(OAuthTokenRow)
        .where(
            OAuthTokenRow.refresh_hash == refresh_hash,
            OAuthTokenRow.replaced_at.is_(None),
            OAuthTokenRow.refresh_expires_at > func.now(),
            OAuthTokenRow.connection_id.in_(
                select(Connection.id)
                .join(
                    Membership,
                    (Membership.organization_id == Connection.organization_id)
                    & (Membership.user_id == Connection.user_id),
                )
                .where(
                    Connection.client_id == client_id,
                    Connection.removed_at.is_(None),
                )
            ),
        )
        .values(replaced_at=func.now(), updated_at=func.now())
        .returning(OAuthTokenRow)
    )
    token_row = updated.scalar_one_or_none()
    if token_row is None:
        return None
    connection = await session.get(Connection, token_row.connection_id)
    if connection is None:
        return None
    return token_row, connection


async def get_active_access_token(
    session: AsyncSession,
    access_hash: str,
) -> tuple[OAuthTokenRow, Connection] | None:
    result = await session.execute(
        select(OAuthTokenRow, Connection)
        .join(Connection, Connection.id == OAuthTokenRow.connection_id)
        .join(
            Membership,
            (Membership.organization_id == Connection.organization_id)
            & (Membership.user_id == Connection.user_id),
        )
        .where(
            OAuthTokenRow.access_hash == access_hash,
            OAuthTokenRow.replaced_at.is_(None),
            OAuthTokenRow.expires_at > func.now(),
            Connection.removed_at.is_(None),
        )
    )
    row = result.one_or_none()
    if row is None:
        return None
    return row[0], row[1]


async def remove_connection_by_id_everywhere(
    session: AsyncSession,
    connection_id: UUID,
) -> bool:
    result = await session.execute(
        update(Connection)
        .where(Connection.id == connection_id, Connection.removed_at.is_(None))
        .values(removed_at=func.now(), updated_at=func.now())
        .returning(Connection.id)
    )
    return result.scalar_one_or_none() is not None


async def delete_expired_oauth_rows_everywhere(session: AsyncSession) -> int:
    requests_deleted = await session.execute(
        delete(OAuthRequest).where(OAuthRequest.expires_at < func.now()).returning(OAuthRequest.id)
    )
    codes_deleted = await session.execute(
        delete(OAuthCode).where(OAuthCode.expires_at < func.now()).returning(OAuthCode.id)
    )
    tokens_deleted = await session.execute(
        delete(OAuthTokenRow)
        .where(OAuthTokenRow.refresh_expires_at < func.now())
        .returning(OAuthTokenRow.id)
    )
    return (
        len(requests_deleted.scalars().all())
        + len(codes_deleted.scalars().all())
        + len(tokens_deleted.scalars().all())
    )
