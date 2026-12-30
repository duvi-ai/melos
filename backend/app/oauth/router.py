from uuid import UUID

from fastapi import APIRouter, Response

from app.database import Session
from app.oauth import service as oauth
from app.oauth.schemas import (
    ConnectionCreatedOut,
    ConnectionIn,
    ConnectionListOut,
    ConnectionOut,
)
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
