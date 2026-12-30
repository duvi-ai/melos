from datetime import timedelta
from uuid import UUID

from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.oauth.models import Connection, OAuthClient, OAuthCode, OAuthRequest, OAuthTokenRow

KEEP_CLIENT = timedelta(days=1)
REQUEST_LASTS = timedelta(minutes=10)
CODE_LASTS = timedelta(minutes=1)
REFRESH_LASTS = timedelta(days=90)


async def get_client(session: AsyncSession, client_id: str) -> tuple[OAuthClient, bool] | None:
    result = await session.execute(
        select(OAuthClient, OAuthClient.fetched_at > func.now() - KEEP_CLIENT).where(
            OAuthClient.client_id == client_id
        )
    )
    row = result.one_or_none()
    return (row[0], row[1]) if row else None


async def save_client(
    session: AsyncSession,
    *,
    client_id: str,
    name: str,
    redirect_uris: list[str],
) -> OAuthClient:
    read = {"name": name, "redirect_uris": redirect_uris, "fetched_at": func.now()}
    result = await session.execute(
        insert(OAuthClient)
        .values(client_id=client_id, **read)
        .on_conflict_do_update(index_elements=["client_id"], set_=read)
        .returning(OAuthClient)
        .execution_options(populate_existing=True)
    )
    return result.scalar_one()


async def insert_request(
    session: AsyncSession,
    *,
    id_hash: str,
    client_id: str,
    redirect_uri: str,
    redirect_uri_given: bool,
    state: str | None,
    code_challenge: str,
    resource: str,
) -> None:
    await session.execute(
        insert(OAuthRequest).values(
            id_hash=id_hash,
            client_id=client_id,
            redirect_uri=redirect_uri,
            redirect_uri_given=redirect_uri_given,
            state=state,
            code_challenge=code_challenge,
            resource=resource,
            expires_at=func.now() + REQUEST_LASTS,
        )
    )


async def get_request(session: AsyncSession, id_hash: str) -> tuple[OAuthRequest, str] | None:
    result = await session.execute(
        select(OAuthRequest, OAuthClient.name)
        .join(OAuthClient, OAuthClient.client_id == OAuthRequest.client_id)
        .where(
            OAuthRequest.id_hash == id_hash,
            OAuthRequest.used_at.is_(None),
            OAuthRequest.expires_at > func.now(),
        )
    )
    row = result.one_or_none()
    return (row[0], row[1]) if row else None


async def use_request(session: AsyncSession, request_id: UUID) -> bool:
    result = await session.execute(
        update(OAuthRequest)
        .where(OAuthRequest.id == request_id, OAuthRequest.used_at.is_(None))
        .values(used_at=func.now())
        .returning(OAuthRequest.id)
    )
    return result.scalar_one_or_none() is not None


async def insert_code(
    session: AsyncSession,
    *,
    code_hash: str,
    connection: Connection,
    request: OAuthRequest,
) -> None:
    await session.execute(
        insert(OAuthCode).values(
            organization_id=connection.organization_id,
            connection_id=connection.id,
            user_id=connection.user_id,
            code_hash=code_hash,
            client_id=request.client_id,
            redirect_uri=request.redirect_uri,
            redirect_uri_given=request.redirect_uri_given,
            code_challenge=request.code_challenge,
            resource=request.resource,
            expires_at=func.now() + CODE_LASTS,
        )
    )


async def get_code(session: AsyncSession, code_hash: str, client_id: str) -> OAuthCode | None:
    result = await session.execute(
        select(OAuthCode)
        .join(Connection, Connection.id == OAuthCode.connection_id)
        .where(
            OAuthCode.code_hash == code_hash,
            OAuthCode.client_id == client_id,
            Connection.removed_at.is_(None),
        )
    )
    return result.scalar_one_or_none()


async def use_code(session: AsyncSession, code_hash: str, client_id: str) -> OAuthCode | None:
    result = await session.execute(
        update(OAuthCode)
        .where(
            OAuthCode.code_hash == code_hash,
            OAuthCode.client_id == client_id,
            OAuthCode.used_at.is_(None),
        )
        .values(used_at=func.now())
        .returning(OAuthCode)
    )
    return result.scalar_one_or_none()


async def insert_tokens(
    session: AsyncSession,
    *,
    organization_id: UUID,
    connection_id: UUID,
    resource: str,
    access_hash: str,
    access_lasts: timedelta,
    refresh_hash: str,
) -> None:
    await session.execute(
        insert(OAuthTokenRow).values(
            organization_id=organization_id,
            connection_id=connection_id,
            resource=resource,
            access_hash=access_hash,
            expires_at=func.now() + access_lasts,
            refresh_hash=refresh_hash,
            refresh_expires_at=func.now() + REFRESH_LASTS,
        )
    )


async def get_by_access_hash(
    session: AsyncSession,
    access_hash: str,
) -> tuple[Connection, OAuthTokenRow] | None:
    result = await session.execute(
        select(Connection, OAuthTokenRow)
        .join(Connection, Connection.id == OAuthTokenRow.connection_id)
        .where(
            OAuthTokenRow.access_hash == access_hash,
            OAuthTokenRow.replaced_at.is_(None),
            OAuthTokenRow.expires_at > func.now(),
            Connection.removed_at.is_(None),
        )
    )
    row = result.one_or_none()
    return (row[0], row[1]) if row else None


async def get_by_refresh_hash(
    session: AsyncSession,
    refresh_hash: str,
    client_id: str,
) -> OAuthTokenRow | None:
    result = await session.execute(
        select(OAuthTokenRow)
        .join(Connection, Connection.id == OAuthTokenRow.connection_id)
        .where(
            OAuthTokenRow.refresh_hash == refresh_hash,
            OAuthTokenRow.refresh_expires_at > func.now(),
            Connection.client_id == client_id,
            Connection.removed_at.is_(None),
        )
    )
    return result.scalar_one_or_none()


async def replace_tokens(session: AsyncSession, token_id: UUID) -> bool:
    result = await session.execute(
        update(OAuthTokenRow)
        .where(OAuthTokenRow.id == token_id, OAuthTokenRow.replaced_at.is_(None))
        .values(replaced_at=func.now())
        .returning(OAuthTokenRow.id)
    )
    return result.scalar_one_or_none() is not None


async def delete_expired(session: AsyncSession) -> None:
    await session.execute(delete(OAuthRequest).where(OAuthRequest.expires_at < func.now()))
    await session.execute(delete(OAuthCode).where(OAuthCode.expires_at < func.now()))
    await session.execute(
        delete(OAuthTokenRow).where(OAuthTokenRow.refresh_expires_at < func.now())
    )
    in_use = select(Connection.id).where(
        Connection.client_id == OAuthClient.client_id,
        Connection.removed_at.is_(None),
    )
    await session.execute(
        delete(OAuthClient).where(
            OAuthClient.fetched_at < func.now() - KEEP_CLIENT,
            ~in_use.exists(),
        )
    )
