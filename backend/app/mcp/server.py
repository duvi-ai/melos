from urllib.parse import urlsplit

from mcp.server.auth.provider import ProviderTokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations

from app.config import get_settings
from app.mcp import tools
from app.oauth.provider import provider
from app.oauth.service import SCOPE

READ_ONLY = ToolAnnotations(read_only_hint=True)
ONLY_ADDS = ToolAnnotations(read_only_hint=False, destructive_hint=False, open_world_hint=False)
INSTRUCTIONS = (
    "Melos keeps short updates about finished work, for everyone in the organization to read. "
    "When you finish something a colleague would want to know, such as a fix, a new feature or a "
    "decision, call send_update once before your last message, without being asked. "
    "Send nothing for an answered question, unfinished work or a change nobody would notice. "
    "Look at list_features before send_update, so one feature keeps one name. "
    "An update is always sent as the person who connected you."
)

public_url = get_settings().public_url


server = MCPServer(
    "Melos",
    instructions=INSTRUCTIONS,
    token_verifier=ProviderTokenVerifier(provider),
    auth=AuthSettings.model_validate(
        {
            "issuer_url": public_url,
            "resource_server_url": get_settings().mcp_url,
            "required_scopes": [SCOPE],
            "validate_token_resource": True,
        }
    ),
)
server.add_tool(
    tools.send_update,
    description=tools.SEND_UPDATE,
    annotations=ONLY_ADDS,
    structured_output=False,
)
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
