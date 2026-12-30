from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response

from app.database import Session
from app.organizations.dependencies import CurrentMember
from app.schemas import Data
from app.updates import service as updates
from app.updates.schemas import UpdateFeatureOut, UpdateListOut, UpdateOut, UpdatePersonOut

router = APIRouter(tags=["updates"])


@router.get("/organizations/{organization_id}/updates")
async def list_updates(
    session: Session,
    member: CurrentMember,
    query: Annotated[str | None, Query(max_length=160)] = None,
    feature_id: Annotated[list[UUID] | None, Query()] = None,
    user_id: Annotated[list[UUID] | None, Query()] = None,
    from_day: Annotated[date | None, Query(alias="from")] = None,
    to_day: Annotated[date | None, Query(alias="to")] = None,
    offset_id: UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
) -> Data[UpdateListOut]:
    rows, has_more, next_offset_id = await updates.list_page(
        session,
        member.organization_id,
        query=query,
        feature_ids=feature_id,
        user_ids=user_id,
        from_day=from_day,
        to_day=to_day,
        offset_id=offset_id,
        limit=limit,
    )
    return Data(
        data=UpdateListOut(
            updates=[
                UpdateOut(
                    id=row.id,
                    person=UpdatePersonOut(id=user.id, name=user.name),
                    feature=UpdateFeatureOut(id=feature.id, name=feature.name),
                    headline=row.headline,
                    detail=row.detail,
                    created_at=row.created_at,
                )
                for row, feature, user in rows
            ],
            has_more=has_more,
            next_offset_id=next_offset_id,
        )
    )


@router.get("/organizations/{organization_id}/updates/{update_id}")
async def get_update(
    session: Session,
    member: CurrentMember,
    update_id: UUID,
) -> Data[UpdateOut]:
    row, feature, user = await updates.get(session, member.organization_id, update_id)
    return Data(
        data=UpdateOut(
            id=row.id,
            person=UpdatePersonOut(id=user.id, name=user.name),
            feature=UpdateFeatureOut(id=feature.id, name=feature.name),
            headline=row.headline,
            detail=row.detail,
            created_at=row.created_at,
        )
    )


@router.delete("/organizations/{organization_id}/updates/{update_id}", status_code=204)
async def delete_update(
    session: Session,
    member: CurrentMember,
    update_id: UUID,
) -> Response:
    await updates.delete(session, member.organization_id, member.user_id, update_id)
    return Response(status_code=204)
