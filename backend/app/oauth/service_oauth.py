import json
import secrets
from typing import Any
from urllib.parse import urlparse
from uuid import UUID

from pydantic import AnyUrl, TypeAdapter, ValidationError

from app.auth import service as auth
from app.clients import web
from app.config import get_settings
from app.database import AsyncSession, transaction
from app.errors import AppError
from app.oauth import repository as conn_repo
from app.oauth import repository_oauth as oauth_repo
from app.oauth.models import Connection, OAuthCode, OAuthRequest, OAuthTokenRow
from app.organizations import service as orgs

REQUIRED_SCOPE = "updates"
CLIENT_CACHE_HOURS = 24
REQUEST_MINUTES = 10
CODE_SECONDS = 60
ACCESS_TOKEN_SECONDS = 3600
REFRESH_TOKEN_DAYS = 90
CLEAN_KIND = "oauth.clean"

_ANY_URL_LIST = TypeAdapter(list[AnyUrl])


def expected_resource_url() -> str:
    return f"{get_settings().public_url}/mcp"


def client_host(client_id: str) -> str:
    return urlparse(client_id).hostname or client_id


def validate_client_id_url(client_id: str) -> str:
    parsed = urlparse(client_id)
    if parsed.scheme != "https":
        raise ValueError("client_id must be an https address")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("client_id must not contain credentials")
    if parsed.port not in (None, 443):
        raise ValueError("client_id must use port 443")
    if not parsed.hostname:
        raise ValueError("client_id is missing a host")
    if not parsed.path or parsed.path == "/":
        raise ValueError("client_id must include a path")
    if parsed.fragment:
        raise ValueError("client_id must not contain a fragment")
    return client_id


def parse_client_metadata(client_id: str, raw_body: bytes) -> tuple[str, list[str]]:
    try:
        payload: Any = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("Client metadata is not valid JSON") from exc
    if not isinstance(payload, dict):
        raise ValueError("Client metadata must be an object")
    if payload.get("client_id") != client_id:
        raise ValueError("client_id does not match document address")
    if payload.get("client_secret"):
        raise ValueError("Client metadata must not include a secret")
    auth_method = payload.get("token_endpoint_auth_method")
    if auth_method is not None and auth_method != "none":
        raise ValueError("Client metadata must use public auth method")
    raw_uris = payload.get("redirect_uris")
    if not isinstance(raw_uris, list) or not raw_uris:
        raise ValueError("Client metadata must list redirect_uris")
    try:
        parsed_uris = _ANY_URL_LIST.validate_python(raw_uris)
    except ValidationError as exc:
        raise ValueError("Client metadata has invalid redirect_uris") from exc
    raw_name = payload.get("client_name")
    name = (
        raw_name.strip()[:80]
        if isinstance(raw_name, str) and raw_name.strip()
        else client_host(client_id)
    )
    return name, [str(uri) for uri in parsed_uris]


async def get_or_fetch_client(client_id: str) -> tuple[str, str, list[str]] | None:
    try:
        validate_client_id_url(client_id)
    except ValueError:
        return None
    async with transaction() as session:
        cached = await oauth_repo.get_fresh_client(
            session,
            client_id,
            max_age_hours=CLIENT_CACHE_HOURS,
        )
        if cached is not None:
            return cached.client_id, cached.name, list(cached.redirect_uris)
    try:
        page = await web.fetch_https(client_id, accept="application/json")
    except web.WebFetchError:
        return None
    if page.status_code != 200:
        return None
    try:
        name, redirect_uris = parse_client_metadata(client_id, page.body)
    except ValueError:
        return None
    async with transaction() as session:
        saved = await oauth_repo.upsert_client(
            session,
            client_id=client_id,
            name=name,
            redirect_uris=redirect_uris,
        )
        return saved.client_id, saved.name, list(saved.redirect_uris)


async def create_authorization_request(
    session: AsyncSession,
    *,
    client_id: str,
    redirect_uri: str,
    redirect_uri_given: bool,
    state: str | None,
    code_challenge: str,
    resource: str,
) -> str:
    raw_id = secrets.token_urlsafe(32)
    await oauth_repo.insert_oauth_request(
        session,
        id_hash=auth.hash_token(raw_id),
        client_id=client_id,
        redirect_uri=redirect_uri,
        redirect_uri_given=redirect_uri_given,
        state=state,
        code_challenge=code_challenge,
        resource=resource,
        minutes_valid=REQUEST_MINUTES,
    )
    return raw_id


async def describe_consent_request(
    session: AsyncSession,
    request_id: str,
) -> tuple[OAuthRequest, str, str]:
    req = await oauth_repo.get_active_oauth_request(session, auth.hash_token(request_id))
    if req is None:
        raise AppError("REQUEST_EXPIRED", "This request has expired or was already answered", 410)
    cached = await oauth_repo.get_client_any_age(session, req.client_id)
    host = client_host(req.client_id)
    name = cached.name if cached is not None else host
    return req, name, host


async def decide_consent_request(
    session: AsyncSession,
    *,
    request_id: str,
    user_id: UUID,
    action: str,
    organization_id: UUID | None,
) -> tuple[str, dict[str, str | None]]:
    req = await oauth_repo.consume_oauth_request(session, auth.hash_token(request_id))
    if req is None:
        raise AppError("REQUEST_EXPIRED", "This request has expired or was already answered", 410)
    if action == "cancel":
        return req.redirect_uri, {"error": "access_denied", "state": req.state}
    if organization_id is None:
        raise AppError("VALIDATION_FAILED", "Choose an organization to continue", 422)
    await orgs.get_member(session, organization_id, user_id)
    cached = await oauth_repo.get_client_any_age(session, req.client_id)
    connection_name = cached.name if cached is not None else client_host(req.client_id)
    connection = await oauth_repo.insert_oauth_connection(
        session,
        organization_id,
        user_id,
        name=connection_name,
        client_id=req.client_id,
    )
    raw_code = secrets.token_urlsafe(32)
    await oauth_repo.insert_oauth_code(
        session,
        organization_id=organization_id,
        connection_id=connection.id,
        code_hash=auth.hash_token(raw_code),
        client_id=req.client_id,
        user_id=user_id,
        redirect_uri=req.redirect_uri,
        redirect_uri_given=req.redirect_uri_given,
        code_challenge=req.code_challenge,
        resource=req.resource,
        seconds_valid=CODE_SECONDS,
    )
    return req.redirect_uri, {"code": raw_code, "state": req.state}


async def load_code_with_replay_guard(
    *,
    raw_code: str,
    client_id: str,
) -> OAuthCode | None:
    code_hash = auth.hash_token(raw_code)
    replayed_connection_id: UUID | None = None
    async with transaction() as session:
        found = await oauth_repo.get_code_by_hash(session, code_hash)
        if found is None:
            return None
        row, expired = found
        if row.client_id != client_id:
            return None
        if row.used_at is not None:
            replayed_connection_id = row.connection_id
        elif expired:
            return None
        else:
            return row
    if replayed_connection_id is not None:
        async with transaction() as revoke_session:
            await oauth_repo.remove_connection_by_id_everywhere(
                revoke_session,
                replayed_connection_id,
            )
    return None


async def exchange_code_for_tokens(
    *,
    raw_code: str,
    client_id: str,
) -> tuple[str, str, int] | None:
    code_hash = auth.hash_token(raw_code)
    replayed_connection_id: UUID | None = None
    async with transaction() as session:
        consumed = await oauth_repo.consume_code(
            session,
            code_hash=code_hash,
            client_id=client_id,
        )
        if consumed is not None:
            access_token = secrets.token_urlsafe(32)
            refresh_token = secrets.token_urlsafe(32)
            await oauth_repo.insert_oauth_tokens(
                session,
                organization_id=consumed.organization_id,
                connection_id=consumed.connection_id,
                access_hash=auth.hash_token(access_token),
                refresh_hash=auth.hash_token(refresh_token),
                resource=consumed.resource,
                access_seconds=ACCESS_TOKEN_SECONDS,
                refresh_days=REFRESH_TOKEN_DAYS,
            )
            return access_token, refresh_token, ACCESS_TOKEN_SECONDS
        found = await oauth_repo.get_code_by_hash(session, code_hash)
        if found is not None:
            existing, _ = found
            if existing.client_id == client_id and existing.used_at is not None:
                replayed_connection_id = existing.connection_id
    if replayed_connection_id is not None:
        async with transaction() as revoke_session:
            await oauth_repo.remove_connection_by_id_everywhere(
                revoke_session,
                replayed_connection_id,
            )
    return None


async def load_refresh_with_replay_guard(
    *,
    raw_refresh: str,
    client_id: str,
) -> tuple[OAuthTokenRow, Connection] | None:
    refresh_hash = auth.hash_token(raw_refresh)
    replayed_connection_id: UUID | None = None
    async with transaction() as session:
        found = await oauth_repo.get_refresh_by_hash(session, refresh_hash)
        if found is None:
            return None
        token_row, connection, expired = found
        if connection.client_id != client_id:
            return None
        if token_row.replaced_at is not None:
            replayed_connection_id = connection.id
        elif connection.removed_at is not None or expired:
            return None
        else:
            return token_row, connection
    if replayed_connection_id is not None:
        async with transaction() as revoke_session:
            await oauth_repo.remove_connection_by_id_everywhere(
                revoke_session,
                replayed_connection_id,
            )
    return None


async def exchange_refresh_for_tokens(
    *,
    raw_refresh: str,
    client_id: str,
) -> tuple[str, str, int] | None:
    refresh_hash = auth.hash_token(raw_refresh)
    replayed_connection_id: UUID | None = None
    async with transaction() as session:
        consumed = await oauth_repo.consume_refresh_token(
            session,
            refresh_hash=refresh_hash,
            client_id=client_id,
        )
        if consumed is not None:
            token_row, connection = consumed
            access_token = secrets.token_urlsafe(32)
            refresh_token = secrets.token_urlsafe(32)
            await oauth_repo.insert_oauth_tokens(
                session,
                organization_id=connection.organization_id,
                connection_id=connection.id,
                access_hash=auth.hash_token(access_token),
                refresh_hash=auth.hash_token(refresh_token),
                resource=token_row.resource,
                access_seconds=ACCESS_TOKEN_SECONDS,
                refresh_days=REFRESH_TOKEN_DAYS,
            )
            return access_token, refresh_token, ACCESS_TOKEN_SECONDS
        found = await oauth_repo.get_refresh_by_hash(session, refresh_hash)
        if found is not None:
            token_row, connection, _ = found
            if connection.client_id == client_id and token_row.replaced_at is not None:
                replayed_connection_id = connection.id
    if replayed_connection_id is not None:
        async with transaction() as revoke_session:
            await oauth_repo.remove_connection_by_id_everywhere(
                revoke_session,
                replayed_connection_id,
            )
    return None


async def load_access_token_row(
    session: AsyncSession,
    raw_access_token: str,
) -> tuple[OAuthTokenRow, Connection] | None:
    found = await oauth_repo.get_active_access_token(
        session,
        auth.hash_token(raw_access_token),
    )
    if found is None:
        return None
    token_row, connection = found
    await conn_repo.touch_connection(session, connection.organization_id, connection.id)
    return token_row, connection


async def revoke_connection_by_id(session: AsyncSession, connection_id: UUID) -> None:
    await oauth_repo.remove_connection_by_id_everywhere(session, connection_id)


async def clean_expired(session: AsyncSession) -> int:
    return await oauth_repo.delete_expired_oauth_rows_everywhere(session)
