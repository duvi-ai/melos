import re
from uuid import UUID

from mcp.server.auth.provider import (
    AccessToken,
    AuthorizationCode,
    AuthorizationParams,
    AuthorizeError,
    OAuthAuthorizationServerProvider,
    RefreshToken,
    TokenError,
)
from mcp.shared.auth import InvalidRedirectUriError, OAuthClientInformationFull, OAuthToken
from pydantic import AnyUrl

from app.config import get_settings
from app.database import transaction
from app.oauth import service as connections
from app.oauth import service_oauth as oauth
from app.oauth.service import SCOPE

CODE_CHALLENGE = re.compile(r"[A-Za-z0-9_-]{43}")
MAX_STATE_LENGTH = 2000


def _without_port(uri: AnyUrl) -> tuple[str | None, ...]:
    return uri.host, uri.username, uri.password, uri.path, uri.query, uri.fragment


class Client(OAuthClientInformationFull):
    def validate_redirect_uri(self, redirect_uri: AnyUrl | None) -> AnyUrl:
        if redirect_uri is not None and oauth.is_loopback(redirect_uri):
            for known in self.redirect_uris or []:
                if oauth.is_loopback(known) and _without_port(known) == _without_port(redirect_uri):
                    return redirect_uri
            raise InvalidRedirectUriError("redirect_uri isn't one of this client's")
        return super().validate_redirect_uri(redirect_uri)


def _to_oauth_token(tokens: oauth.Tokens | None) -> OAuthToken:
    if tokens is None:
        raise TokenError("invalid_grant", "It was already used, or is too old")
    return OAuthToken(
        access_token=tokens.access,
        refresh_token=tokens.refresh,
        expires_in=int(oauth.ACCESS_LASTS.total_seconds()),
        scope=SCOPE,
    )


class Provider(OAuthAuthorizationServerProvider[AuthorizationCode, RefreshToken, AccessToken]):
    async def get_client(self, client_id: str) -> OAuthClientInformationFull | None:
        client = await oauth.get_client(client_id)
        if client is None:
            return None
        return Client(
            client_id=client.client_id,
            client_name=client.name,
            redirect_uris=[AnyUrl(uri) for uri in client.redirect_uris],
            token_endpoint_auth_method="none",  # noqa: S106
            scope=SCOPE,
        )

    async def register_client(self, client_info: OAuthClientInformationFull) -> None:
        raise NotImplementedError

    async def authorize(
        self,
        client: OAuthClientInformationFull,
        params: AuthorizationParams,
    ) -> str:
        state = params.state or ""
        if len(state) > MAX_STATE_LENGTH or "\0" in state:
            raise AuthorizeError("invalid_request", "state is too long, or has unusable characters")
        if not CODE_CHALLENGE.fullmatch(params.code_challenge):
            raise AuthorizeError("invalid_request", "code_challenge isn't a SHA-256 hash")
        resource = get_settings().mcp_url
        if params.resource != resource:
            raise AuthorizeError("invalid_target", f"resource must be {resource}")
        async with transaction() as session:
            request_id = await oauth.create_request(
                session,
                client_id=client.client_id,
                redirect_uri=str(params.redirect_uri),
                redirect_uri_given=params.redirect_uri_provided_explicitly,
                state=params.state,
                code_challenge=params.code_challenge,
                resource=resource,
            )
        return f"{get_settings().public_url}/connect/{request_id}"

    async def load_authorization_code(
        self,
        client: OAuthClientInformationFull,
        authorization_code: str,
    ) -> AuthorizationCode | None:
        async with transaction() as session:
            row = await oauth.load_code(session, authorization_code, client.client_id)
        if row is None:
            return None
        return AuthorizationCode(
            code=authorization_code,
            scopes=[SCOPE],
            expires_at=row.expires_at.timestamp(),
            client_id=row.client_id,
            code_challenge=row.code_challenge,
            redirect_uri=AnyUrl(row.redirect_uri),
            redirect_uri_provided_explicitly=row.redirect_uri_given,
            resource=row.resource,
        )

    async def exchange_authorization_code(
        self,
        client: OAuthClientInformationFull,
        authorization_code: AuthorizationCode,
    ) -> OAuthToken:
        async with transaction() as session:
            tokens = await oauth.swap_code(session, authorization_code.code, client.client_id)
        return _to_oauth_token(tokens)

    async def load_refresh_token(
        self,
        client: OAuthClientInformationFull,
        refresh_token: str,
    ) -> RefreshToken | None:
        async with transaction() as session:
            row = await oauth.load_refresh(session, refresh_token, client.client_id)
        if row is None:
            return None
        return RefreshToken(
            token=refresh_token,
            client_id=client.client_id,
            scopes=[SCOPE],
            resource=row.resource,
            subject=str(row.connection_id),
        )

    async def exchange_refresh_token(
        self,
        client: OAuthClientInformationFull,
        refresh_token: RefreshToken,
        scopes: list[str],
    ) -> OAuthToken:
        async with transaction() as session:
            tokens = await oauth.swap_refresh(session, refresh_token.token, client.client_id)
        return _to_oauth_token(tokens)

    async def load_access_token(self, token: str) -> AccessToken | None:
        async with transaction() as session:
            used = await connections.use_token(session, token)
        if used is None:
            return None
        return AccessToken(
            token=token,
            client_id=used.connection.client_id or str(used.connection.id),
            scopes=[SCOPE],
            expires_at=used.expires_at and int(used.expires_at.timestamp()),
            resource=used.resource,
            subject=str(used.connection.id),
        )

    async def revoke_token(self, token: AccessToken | RefreshToken) -> None:
        async with transaction() as session:
            await oauth.end_connection(session, UUID(token.subject))


provider = Provider()
