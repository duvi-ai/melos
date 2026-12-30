from urllib.parse import urlparse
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
from pydantic import AnyUrl, TypeAdapter

from app.config import get_settings
from app.database import transaction
from app.oauth import service_oauth as oauth_flow

LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}
TOKEN_TYPE = "Bearer"  # noqa: S105
PUBLIC_AUTH_METHOD = "none"
_ANY_URL = TypeAdapter(AnyUrl)


def _uris_match(requested: AnyUrl, registered: AnyUrl) -> bool:
    req_str = str(requested)
    reg_str = str(registered)
    if req_str == reg_str:
        return True
    req = urlparse(req_str)
    reg = urlparse(reg_str)
    if req.scheme != "http" or reg.scheme != "http":
        return False
    if req.hostname not in LOOPBACK_HOSTS or reg.hostname != req.hostname:
        return False
    return (
        req.username == reg.username
        and req.password == reg.password
        and req.path == reg.path
        and req.params == reg.params
        and req.query == reg.query
        and req.fragment == reg.fragment
    )


class MelosOAuthClient(OAuthClientInformationFull):
    def validate_redirect_uri(self, redirect_uri: AnyUrl | None) -> AnyUrl:
        if redirect_uri is None:
            if self.redirect_uris and len(self.redirect_uris) == 1:
                return self.redirect_uris[0]
            raise InvalidRedirectUriError(
                "redirect_uri must be specified unless the client has exactly one registered URI"
            )
        if self.redirect_uris:
            for registered in self.redirect_uris:
                if _uris_match(redirect_uri, registered):
                    return redirect_uri
        raise InvalidRedirectUriError(f"Redirect URI '{redirect_uri}' not registered for client")


class MelosOAuthProvider(
    OAuthAuthorizationServerProvider[AuthorizationCode, RefreshToken, AccessToken]
):
    async def get_client(self, client_id: str) -> OAuthClientInformationFull | None:
        loaded = await oauth_flow.get_or_fetch_client(client_id)
        if loaded is None:
            return None
        resolved_id, name, redirect_uris = loaded
        return MelosOAuthClient(
            client_id=resolved_id,
            client_name=name,
            redirect_uris=[_ANY_URL.validate_python(uri) for uri in redirect_uris],
            token_endpoint_auth_method=PUBLIC_AUTH_METHOD,
            grant_types=["authorization_code", "refresh_token"],
            response_types=["code"],
            scope=oauth_flow.REQUIRED_SCOPE,
        )

    async def register_client(self, client_info: OAuthClientInformationFull) -> None:
        raise NotImplementedError("Dynamic client registration is not supported")

    async def authorize(
        self,
        client: OAuthClientInformationFull,
        params: AuthorizationParams,
    ) -> str:
        expected = oauth_flow.expected_resource_url()
        if not params.resource or params.resource != expected:
            raise AuthorizeError(
                error="invalid_target",
                error_description="resource must match this MCP server",
            )
        async with transaction() as session:
            request_id = await oauth_flow.create_authorization_request(
                session,
                client_id=client.client_id,
                redirect_uri=str(params.redirect_uri),
                redirect_uri_given=params.redirect_uri_provided_explicitly,
                state=params.state,
                code_challenge=params.code_challenge,
                resource=params.resource,
            )
        return f"{get_settings().public_url}/connect/{request_id}"

    async def load_authorization_code(
        self,
        client: OAuthClientInformationFull,
        authorization_code: str,
    ) -> AuthorizationCode | None:
        row = await oauth_flow.load_code_with_replay_guard(
            raw_code=authorization_code,
            client_id=client.client_id,
        )
        if row is None:
            return None
        return AuthorizationCode(
            code=authorization_code,
            scopes=[oauth_flow.REQUIRED_SCOPE],
            expires_at=row.expires_at.timestamp(),
            client_id=row.client_id,
            code_challenge=row.code_challenge,
            redirect_uri=_ANY_URL.validate_python(row.redirect_uri),
            redirect_uri_provided_explicitly=row.redirect_uri_given,
            resource=row.resource,
            subject=str(row.connection_id),
        )

    async def exchange_authorization_code(
        self,
        client: OAuthClientInformationFull,
        authorization_code: AuthorizationCode,
    ) -> OAuthToken:
        issued = await oauth_flow.exchange_code_for_tokens(
            raw_code=authorization_code.code,
            client_id=client.client_id,
        )
        if issued is None:
            raise TokenError(
                error="invalid_grant",
                error_description="authorization code is invalid or already used",
            )
        access_token, refresh_token, expires_in = issued
        return OAuthToken(
            access_token=access_token,
            token_type=TOKEN_TYPE,
            expires_in=expires_in,
            scope=oauth_flow.REQUIRED_SCOPE,
            refresh_token=refresh_token,
        )

    async def load_refresh_token(
        self,
        client: OAuthClientInformationFull,
        refresh_token: str,
    ) -> RefreshToken | None:
        found = await oauth_flow.load_refresh_with_replay_guard(
            raw_refresh=refresh_token,
            client_id=client.client_id,
        )
        if found is None:
            return None
        token_row, connection = found
        return RefreshToken(
            token=refresh_token,
            client_id=connection.client_id or "",
            scopes=[oauth_flow.REQUIRED_SCOPE],
            expires_at=int(token_row.refresh_expires_at.timestamp()),
            resource=token_row.resource,
            subject=str(connection.id),
        )

    async def exchange_refresh_token(
        self,
        client: OAuthClientInformationFull,
        refresh_token: RefreshToken,
        scopes: list[str],
    ) -> OAuthToken:
        issued = await oauth_flow.exchange_refresh_for_tokens(
            raw_refresh=refresh_token.token,
            client_id=client.client_id,
        )
        if issued is None:
            raise TokenError(
                error="invalid_grant",
                error_description="refresh token is invalid or already used",
            )
        access_token, new_refresh_token, expires_in = issued
        return OAuthToken(
            access_token=access_token,
            token_type=TOKEN_TYPE,
            expires_in=expires_in,
            scope=" ".join(scopes) if scopes else oauth_flow.REQUIRED_SCOPE,
            refresh_token=new_refresh_token,
        )

    async def load_access_token(self, token: str) -> AccessToken | None:
        async with transaction() as session:
            found = await oauth_flow.load_access_token_row(session, token)
            if found is None:
                return None
            token_row, connection = found
            return AccessToken(
                token=token,
                client_id=connection.client_id or str(connection.id),
                scopes=[oauth_flow.REQUIRED_SCOPE],
                expires_at=int(token_row.expires_at.timestamp()),
                resource=token_row.resource,
                subject=str(connection.id),
            )

    async def revoke_token(self, token: AccessToken | RefreshToken) -> None:
        if not token.subject:
            return
        try:
            connection_id = UUID(token.subject)
        except ValueError:
            return
        async with transaction() as session:
            await oauth_flow.revoke_connection_by_id(session, connection_id)
