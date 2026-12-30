from urllib.parse import urlsplit
from uuid import UUID

from fastapi import APIRouter, Response
from mcp.server.auth.provider import construct_redirect_uri

from app.auth.dependencies import CurrentUser
from app.config import get_settings
from app.database import Session
from app.oauth import service as oauth
from app.oauth import service_oauth as sign_in
from app.oauth.schemas import (
    AnswerIn,
    AnswerOut,
    ConnectionCreatedOut,
    ConnectionIn,
    ConnectionListOut,
    ConnectionOut,
    RequestOrganizationOut,
    RequestOut,
)
from app.organizations import service as orgs
from app.organizations.dependencies import CurrentMember
from app.schemas import Data

router = APIRouter(tags=["connections"])


@router.get("/organizations/{organization_id}/connections")
async def list_connections(session: Session, member: CurrentMember) -> Data[ConnectionListOut]:
    rows = await oauth.list_connections(session, member.organization_id, member.user_id)
    return Data(
        data=ConnectionListOut(connections=[ConnectionOut.model_validate(row) for row in rows])
    )


@router.post("/organizations/{organization_id}/connections", status_code=201)
async def create_connection(
    session: Session,
    member: CurrentMember,
    body: ConnectionIn,
) -> Data[ConnectionCreatedOut]:
    connection, key = await oauth.create_key(
        session, member.organization_id, member.user_id, body.name
    )
    shown = ConnectionOut.model_validate(connection)
    return Data(data=ConnectionCreatedOut(**shown.model_dump(), key=key))


@router.patch("/organizations/{organization_id}/connections/{connection_id}")
async def patch_connection(
    session: Session,
    member: CurrentMember,
    connection_id: UUID,
    body: ConnectionIn,
) -> Data[ConnectionOut]:
    connection = await oauth.rename_connection(
        session, member.organization_id, member.user_id, connection_id, body.name
    )
    return Data(data=ConnectionOut.model_validate(connection))


@router.delete("/organizations/{organization_id}/connections/{connection_id}", status_code=204)
async def delete_connection(
    session: Session,
    member: CurrentMember,
    connection_id: UUID,
) -> Response:
    await oauth.remove_connection(session, member.organization_id, member.user_id, connection_id)
    return Response(status_code=204)


@router.get("/connect/{request_id}")
async def get_request(session: Session, user: CurrentUser, request_id: str) -> Data[RequestOut]:
    request, client_name = await sign_in.get_request(session, request_id)
    memberships = await orgs.list_for_user(session, user.id)
    return Data(
        data=RequestOut(
            client_name=client_name,
            client_host=urlsplit(request.client_id).hostname or "",
            redirect_host=urlsplit(request.redirect_uri).hostname or "",
            organizations=[
                RequestOrganizationOut(id=org.id, name=org.name) for org, _ in memberships
            ],
        )
    )


@router.post("/connect/{request_id}")
async def answer_request(
    session: Session,
    user: CurrentUser,
    request_id: str,
    body: AnswerIn,
) -> Data[AnswerOut]:
    if body.organization_id is None:
        request = await sign_in.cancel(session, request_id)
        answer = {"error": "access_denied"}
    else:
        request, code = await sign_in.allow(session, request_id, user.id, body.organization_id)
        answer = {"code": code}
    return Data(
        data=AnswerOut(
            redirect_to=construct_redirect_uri(
                request.redirect_uri,
                **answer,
                state=request.state,
                iss=get_settings().public_url,
            )
        )
    )
