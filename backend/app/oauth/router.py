from uuid import UUID

from fastapi import APIRouter, Response

from app.database import Session
from app.oauth import service as oauth
from app.oauth.schemas import (
    ConnectionCreatedOut,
    ConnectionCreateIn,
    ConnectionListOut,
    ConnectionOut,
    ConnectionPatchIn,
)
from app.organizations.dependencies import CurrentMember
from app.schemas import Data

router = APIRouter(tags=["connections"])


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
