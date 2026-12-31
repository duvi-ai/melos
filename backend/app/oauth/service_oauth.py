import secrets
from datetime import timedelta
from typing import Annotated, Literal, NamedTuple
from urllib.parse import urlsplit
from uuid import UUID

from pydantic import AnyUrl, BaseModel, Field, ValidationError

from app.auth.service import hash_token
from app.clients import web
from app.database import AsyncSession, transaction
from app.errors import AppError
from app.events import service as events
from app.oauth import repository as connections_repo
from app.oauth import repository_oauth as oauth_repo
from app.oauth.models import OAuthClient, OAuthCode, OAuthRequest, OAuthTokenRow
from app.organizations import service as orgs
from app.schemas import Line

ACCESS_LASTS = timedelta(hours=1)
LOOPBACK = {"localhost", "127.0.0.1", "[::1]"}
MAX_CLIENT_ID_LENGTH = 500
MAX_NAME_LENGTH = 80


class Tokens(NamedTuple):
    access: str
    refresh: str


class ClientDocument(BaseModel):
    client_id: str
    client_name: Annotated[Line, Field(min_length=1)]
    redirect_uris: list[AnyUrl]
    token_endpoint_auth_method: Literal["none"] | None = None
    client_secret: None = None


def is_loopback(uri: AnyUrl) -> bool:
    return uri.scheme == "http" and uri.host in LOOPBACK


def _is_client_address(client_id: str) -> bool:
    if len(client_id) > MAX_CLIENT_ID_LENGTH or not (
        client_id.isascii() and client_id.isprintable()
    ):
        return False
    try:
        parts = urlsplit(client_id)
    except ValueError:
        return False
    return parts.scheme == "https" and len(parts.path) > 1 and "#" not in client_id


def _read_document(client_id: str, body: bytes) -> tuple[str, list[str]] | None:
    try:
        document = ClientDocument.model_validate_json(body)
    except ValidationError:
        return None
    uris = [str(uri) for uri in document.redirect_uris if uri.scheme == "https" or is_loopback(uri)]
    if document.client_id != client_id or not uris:
        return None
    return document.client_name[:MAX_NAME_LENGTH], uris


async def get_client(client_id: str) -> OAuthClient | None:
    if not _is_client_address(client_id):
        return None
    async with transaction() as session:
        known = await oauth_repo.get_client(session, client_id)
    if known and known[1]:
        return known[0]
    try:
        body = await web.read(client_id)
    except web.WebError:
        return known[0] if known else None
    document = _read_document(client_id, body)
    if document is None:
        return None
    name, redirect_uris = document
    async with transaction() as session:
        return await oauth_repo.save_client(
            session, client_id=client_id, name=name, redirect_uris=redirect_uris
        )


async def create_request(
    session: AsyncSession,
    *,
    client_id: str,
    redirect_uri: str,
    redirect_uri_given: bool,
    state: str | None,
    code_challenge: str,
    resource: str,
) -> str:
    request_id = secrets.token_urlsafe(32)
    await oauth_repo.insert_request(
        session,
        id_hash=hash_token(request_id),
        client_id=client_id,
        redirect_uri=redirect_uri,
        redirect_uri_given=redirect_uri_given,
        state=state,
        code_challenge=code_challenge,
        resource=resource,
    )
    return request_id


async def get_request(session: AsyncSession, request_id: str) -> tuple[OAuthRequest, str]:
    found = await oauth_repo.get_request(session, hash_token(request_id))
    if found is None:
        raise AppError("REQUEST_EXPIRED", "This request is too old or was already answered", 410)
    return found


async def _use_request(session: AsyncSession, request_id: str) -> tuple[OAuthRequest, str]:
    request, client_name = await get_request(session, request_id)
    if not await oauth_repo.use_request(session, request.id):
        raise AppError("REQUEST_EXPIRED", "This request is too old or was already answered", 410)
    return request, client_name


async def cancel(session: AsyncSession, request_id: str) -> OAuthRequest:
    request, _ = await _use_request(session, request_id)
    return request


async def allow(
    session: AsyncSession,
    request_id: str,
    user_id: UUID,
    organization_id: UUID,
) -> tuple[OAuthRequest, str]:
    await orgs.get_member(session, organization_id, user_id)
    request, client_name = await _use_request(session, request_id)
    connection = await connections_repo.insert_connection(
        session, organization_id, user_id, name=client_name, client_id=request.client_id
    )
    code = secrets.token_urlsafe(32)
    await oauth_repo.insert_code(
        session, code_hash=hash_token(code), connection=connection, request=request
    )
    events.tell_organization(session, organization_id, "member", user_id)
    return request, code


async def _issue(
    session: AsyncSession,
    organization_id: UUID,
    connection_id: UUID,
    resource: str,
) -> Tokens:
    tokens = Tokens(secrets.token_urlsafe(32), secrets.token_urlsafe(32))
    await oauth_repo.insert_tokens(
        session,
        organization_id=organization_id,
        connection_id=connection_id,
        resource=resource,
        access_hash=hash_token(tokens.access),
        access_lasts=ACCESS_LASTS,
        refresh_hash=hash_token(tokens.refresh),
    )
    return tokens


async def load_code(session: AsyncSession, code: str, client_id: str) -> OAuthCode | None:
    row = await oauth_repo.get_code(session, hash_token(code), client_id)
    if row is None or row.used_at is None:
        return row
    await end_connection(session, row.connection_id)
    return None


async def swap_code(session: AsyncSession, code: str, client_id: str) -> Tokens | None:
    row = await oauth_repo.use_code(session, hash_token(code), client_id)
    if row is None:
        await load_code(session, code, client_id)
        return None
    return await _issue(session, row.organization_id, row.connection_id, row.resource)


async def load_refresh(session: AsyncSession, token: str, client_id: str) -> OAuthTokenRow | None:
    return await oauth_repo.get_by_refresh_hash(session, hash_token(token), client_id)


async def swap_refresh(session: AsyncSession, token: str, client_id: str) -> Tokens | None:
    row = await load_refresh(session, token, client_id)
    if row is None:
        return None
    if not await oauth_repo.replace_tokens(session, row.id):
        await end_connection(session, row.connection_id)
        return None
    return await _issue(session, row.organization_id, row.connection_id, row.resource)


async def end_connection(session: AsyncSession, connection_id: UUID) -> None:
    ended = await connections_repo.end_connection_everywhere(session, connection_id)
    if ended is not None:
        events.tell_organization(session, ended.organization_id, "member", ended.user_id)


async def clean(session: AsyncSession) -> None:
    await oauth_repo.delete_expired(session)
