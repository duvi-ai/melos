from urllib.parse import urlparse

from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from starlette.applications import Starlette

from app.config import get_settings
from app.database import transaction
from app.oauth import service as oauth
from app.oauth import service_oauth as oauth_flow

REQUIRED_SCOPE = oauth_flow.REQUIRED_SCOPE

INSTRUCTIONS = (
    "Melos records short plain-language updates about finished work for an organization. "
    "Call list_features before send_update so existing feature names are reused. "
    "Never include code, secrets, customer names, or private numbers. "
    "The sender is always the connected account and cannot be overridden."
)


class Tokens(TokenVerifier):
    async def verify_token(self, token: str) -> AccessToken | None:
        async with transaction() as session:
            if token.startswith(oauth.KEY_PREFIX):
                connection = await oauth.verify_personal_key(session, token)
                if connection is None:
                    return None
                connection_id = str(connection.id)
                return AccessToken(
                    token=token,
                    client_id=connection_id,
                    scopes=[REQUIRED_SCOPE],
                    resource=oauth_flow.expected_resource_url(),
                    subject=connection_id,
                )
            found = await oauth_flow.load_access_token_row(session, token)
            if found is None:
                return None
            token_row, connection = found
            return AccessToken(
                token=token,
                client_id=connection.client_id or str(connection.id),
                scopes=[REQUIRED_SCOPE],
                expires_at=int(token_row.expires_at.timestamp()),
                resource=token_row.resource,
                subject=str(connection.id),
            )


def _build_server() -> MCPServer:
    public_url = get_settings().public_url
    return MCPServer(
        "Melos",
        instructions=INSTRUCTIONS,
        token_verifier=Tokens(),
        auth=AuthSettings.model_validate(
            {
                "issuer_url": public_url,
                "resource_server_url": f"{public_url}/mcp",
                "required_scopes": [REQUIRED_SCOPE],
                "validate_token_resource": True,
            }
        ),
    )


server = _build_server()


def build_mcp_app() -> Starlette:
    public_url = get_settings().public_url
    parsed = urlparse(public_url)
    return server.streamable_http_app(
        stateless_http=True,
        transport_security=TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=[parsed.netloc],
            allowed_origins=[public_url],
        ),
    )
