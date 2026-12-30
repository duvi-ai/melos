from urllib.parse import urlsplit

from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations
from pydantic import AnyHttpUrl

from app.config import get_settings
from app.database import transaction
from app.mcp import tools
from app.oauth import service as oauth

SCOPE = "updates"
READ_ONLY = ToolAnnotations(read_only_hint=True)
INSTRUCTIONS = (
    "Melos keeps short updates about finished work, for everyone in the organization to read. "
    "Look at list_features before send_update, so one feature keeps one name. "
    "An update is always sent as the person who connected you."
)

public_url = get_settings().public_url
resource = f"{public_url}/mcp"


class Tokens(TokenVerifier):
    async def verify_token(self, token: str) -> AccessToken | None:
        async with transaction() as session:
            connection = await oauth.use_token(session, token)
        if connection is None:
            return None
        return AccessToken(
            token=token,
            client_id=connection.client_id or str(connection.id),
            scopes=[SCOPE],
            resource=resource,
            subject=str(connection.id),
        )


server = MCPServer(
    "Melos",
    instructions=INSTRUCTIONS,
    token_verifier=Tokens(),
    auth=AuthSettings(
        issuer_url=AnyHttpUrl(public_url),
        resource_server_url=AnyHttpUrl(resource),
        required_scopes=[SCOPE],
        validate_token_resource=True,
    ),
)
server.add_tool(tools.send_update, description=tools.SEND_UPDATE, structured_output=False)
server.add_tool(
    tools.list_features,
    description=tools.LIST_FEATURES,
    annotations=READ_ONLY,
    structured_output=False,
)
server.add_tool(
    tools.search_updates,
    description=tools.SEARCH_UPDATES,
    annotations=READ_ONLY,
    structured_output=False,
)

mcp_app = server.streamable_http_app(
    stateless_http=True,
    transport_security=TransportSecuritySettings(
        allowed_hosts=[urlsplit(public_url).netloc],
        allowed_origins=[public_url],
    ),
)
