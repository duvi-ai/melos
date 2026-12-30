from uuid import UUID

from fastapi import APIRouter, Response
from mcp.server.auth.provider import construct_redirect_uri
from mcp.server.auth.routes import build_metadata, cors_middleware, create_auth_routes
from mcp.server.auth.settings import ClientRegistrationOptions, RevocationOptions
from pydantic import AnyHttpUrl
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from app.auth.dependencies import CurrentUser
from app.config import get_settings
from app.database import Session
from app.oauth import service as oauth
from app.oauth import service_oauth as oauth_flow
from app.oauth.provider import MelosOAuthProvider
from app.oauth.schemas import (
    ConnectDecisionIn,
    ConnectDecisionOut,
    ConnectionCreatedOut,
    ConnectionCreateIn,
    ConnectionListOut,
    ConnectionOut,
    ConnectionPatchIn,
    ConnectOrganizationOut,
    ConnectRequestOut,
)
from app.organizations import service as orgs
from app.organizations.dependencies import CurrentMember
from app.schemas import Data

router = APIRouter(tags=["connections"])
oauth_provider = MelosOAuthProvider()


@router.get("/organizations/{organization_id}/connections")
async def list_connections(
    session: Session,
    member: CurrentMember,
) -> Data[ConnectionListOut]:
    rows = await oauth.list_for_member(session, member.organization_id, member.user_id)
    return Data(
        data=ConnectionListOut(connections=[ConnectionOut.model_validate(row) for row in rows])
    )


@router.post("/organizations/{organization_id}/connections", status_code=201)
async def create_connection(
    session: Session,
    member: CurrentMember,
    body: ConnectionCreateIn,
) -> Data[ConnectionCreatedOut]:
    connection, raw_key = await oauth.create_personal_key(
        session,
        member.organization_id,
        member.user_id,
        name=body.name,
    )
    return Data(
        data=ConnectionCreatedOut(
            id=connection.id,
            name=connection.name,
            last_used_at=connection.last_used_at,
            created_at=connection.created_at,
            key=raw_key,
        )
    )


@router.patch("/organizations/{organization_id}/connections/{connection_id}")
async def patch_connection(
    session: Session,
    member: CurrentMember,
    connection_id: UUID,
    body: ConnectionPatchIn,
) -> Data[ConnectionOut]:
    updated = await oauth.rename_connection(
        session,
        member.organization_id,
        member.user_id,
        connection_id,
        name=body.name,
    )
    return Data(data=ConnectionOut.model_validate(updated))


@router.delete("/organizations/{organization_id}/connections/{connection_id}", status_code=204)
async def delete_connection(
    session: Session,
    member: CurrentMember,
    connection_id: UUID,
) -> Response:
    await oauth.remove_connection(session, member.organization_id, member.user_id, connection_id)
    return Response(status_code=204)


@router.get("/connect/{request_id}")
async def get_connect_request(
    session: Session,
    user: CurrentUser,
    request_id: str,
) -> Data[ConnectRequestOut]:
    req, client_name, host = await oauth_flow.describe_consent_request(session, request_id)
    memberships = await orgs.list_for_user(session, user.id)
    return Data(
        data=ConnectRequestOut(
            client_id=req.client_id,
            client_name=client_name,
            client_host=host,
            scope=oauth_flow.REQUIRED_SCOPE,
            expires_at=req.expires_at,
            organizations=[
                ConnectOrganizationOut(id=org.id, name=org.name) for org, _ in memberships
            ],
        )
    )


@router.post("/connect/{request_id}")
async def post_connect_request(
    session: Session,
    user: CurrentUser,
    request_id: str,
    body: ConnectDecisionIn,
) -> Data[ConnectDecisionOut]:
    redirect_uri, params = await oauth_flow.decide_consent_request(
        session,
        request_id=request_id,
        user_id=user.id,
        action=body.action,
        organization_id=body.organization_id,
    )
    return Data(
        data=ConnectDecisionOut(
            redirect_to=construct_redirect_uri(redirect_uri, **params),
        )
    )


def build_oauth_routes() -> list[Route]:
    public_url = get_settings().public_url
    oauth_issuer = AnyHttpUrl(f"{public_url}/oauth")
    registration = ClientRegistrationOptions(valid_scopes=[oauth_flow.REQUIRED_SCOPE])
    revocation = RevocationOptions(enabled=True)
    metadata = build_metadata(
        oauth_issuer,
        None,
        registration,
        revocation,
    ).model_dump(mode="json", exclude_none=True)
    metadata["issuer"] = public_url
    metadata["client_id_metadata_document_supported"] = True
    metadata["token_endpoint_auth_methods_supported"] = ["none"]
    metadata["revocation_endpoint_auth_methods_supported"] = ["none"]

    async def metadata_endpoint(_request: Request) -> Response:
        return JSONResponse(metadata, headers={"Cache-Control": "public, max-age=3600"})

    raw_routes = create_auth_routes(
        oauth_provider,
        issuer_url=oauth_issuer,
        client_registration_options=registration,
        revocation_options=revocation,
    )
    routes: list[Route] = [
        Route(
            "/.well-known/oauth-authorization-server",
            endpoint=cors_middleware(metadata_endpoint, ["GET", "OPTIONS"]),
            methods=["GET", "OPTIONS"],
        )
    ]
    for route in raw_routes:
        if route.path == "/.well-known/oauth-authorization-server":
            continue
        routes.append(
            Route(
                f"/oauth{route.path}",
                endpoint=route.endpoint,
                methods=list(route.methods) if route.methods else None,
            )
        )
    return routes
