from mcp.server.auth.handlers.metadata import MetadataHandler
from mcp.server.auth.routes import build_metadata, cors_middleware, create_auth_routes
from mcp.server.auth.settings import ClientRegistrationOptions, RevocationOptions
from mcp.shared.auth import OAuthMetadata
from pydantic import AnyHttpUrl
from starlette.routing import Route

from app.config import get_settings
from app.oauth.provider import provider
from app.oauth.service import SCOPE

METADATA_PATH = "/.well-known/oauth-authorization-server"

base = AnyHttpUrl(f"{get_settings().public_url}/oauth")
revocation = RevocationOptions(enabled=True)
metadata = OAuthMetadata.model_validate(
    build_metadata(
        base, None, ClientRegistrationOptions(valid_scopes=[SCOPE]), revocation
    ).model_dump()
    | {
        "issuer": get_settings().public_url,
        "token_endpoint_auth_methods_supported": ["none"],
        "revocation_endpoint_auth_methods_supported": ["none"],
        "client_id_metadata_document_supported": True,
        "authorization_response_iss_parameter_supported": True,
    }
)

oauth_routes = [
    Route(METADATA_PATH, cors_middleware(MetadataHandler(metadata).handle, ["GET", "OPTIONS"])),
    *(
        Route(f"/oauth{route.path}", route.endpoint)
        for route in create_auth_routes(provider, issuer_url=base, revocation_options=revocation)
        if route.path != METADATA_PATH
    ),
]
