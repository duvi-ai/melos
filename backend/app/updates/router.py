from collections.abc import Sequence
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response

from app.database import Session
from app.features.schemas import FeatureNameOut
from app.organizations.dependencies import CurrentMember
from app.posts import service as posts
from app.schemas import Data, Day
from app.search import service as search
from app.search.dependencies import CurrentQuestion
from app.updates import service as updates
from app.updates.schemas import (
    CloseListOut,
    CloseOut,
    UpdateListOut,
    UpdateOut,
    UsedInOut,
)
from app.users.schemas import PersonOut

router = APIRouter(tags=["updates"])


async def _to_out(
    session: Session, organization_id: UUID, rows: Sequence[updates.UpdateRow]
) -> list[UpdateOut]:
    using = await posts.list_using(session, organization_id, [row[0].id for row in rows])
    return [
        UpdateOut(
            id=update.id,
            person=PersonOut.model_validate(person),
            feature=FeatureNameOut.model_validate(feature),
            headline=update.headline,
            detail=update.detail,
            created_at=update.created_at,
            posts=[UsedInOut.model_validate(post) for post in using[update.id]],
        )
        for update, feature, person in rows
    ]


@router.get("/organizations/{organization_id}/updates")
async def list_updates(
    question: CurrentQuestion,
    session: Session,
    member: CurrentMember,
    feature_id: Annotated[list[UUID] | None, Query()] = None,
    user_id: Annotated[list[UUID] | None, Query()] = None,
    from_day: Annotated[Day | None, Query(alias="from")] = None,
    to_day: Annotated[Day | None, Query(alias="to")] = None,
    offset_id: UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
) -> Data[UpdateListOut]:
    filters = await updates.read_filters(
        session,
        member.organization_id,
        feature_ids=feature_id,
        user_ids=user_id,
        from_day=from_day,
        to_day=to_day,
    )
    rows, has_more, next_offset_id = await search.list_page(
        session, member.organization_id, question, filters, offset_id=offset_id, limit=limit
    )
    return Data(
        data=UpdateListOut(
            updates=await _to_out(session, member.organization_id, rows),
            has_more=has_more,
            next_offset_id=next_offset_id,
        )
    )


@router.get("/organizations/{organization_id}/updates/{update_id}")
async def get_update(session: Session, member: CurrentMember, update_id: UUID) -> Data[UpdateOut]:
    row = await updates.get(session, member.organization_id, update_id)
    [update] = await _to_out(session, member.organization_id, [row])
    return Data(data=update)


@router.get("/organizations/{organization_id}/updates/{update_id}/close")
async def list_close_updates(
    session: Session, member: CurrentMember, update_id: UUID
) -> Data[CloseListOut]:
    opened = await updates.get(session, member.organization_id, update_id)
    close = await search.close_to(session, member.organization_id, update_id)
    rows = [opened, *(row for near in close for row in (near.row, *near.further))]
    shown = {update.id: update for update in await _to_out(session, member.organization_id, rows)}
    return Data(
        data=CloseListOut(
            update=shown[update_id],
            close=[
                CloseOut(
                    update=shown[near.row[0].id],
                    score=round(near.score * 100),
                    linked=near.linked,
                    further=[shown[row[0].id] for row in near.further],
                )
                for near in close
            ],
        )
    )


@router.delete("/organizations/{organization_id}/updates/{update_id}", status_code=204)
async def delete_update(session: Session, member: CurrentMember, update_id: UUID) -> Response:
    await updates.delete(session, member.organization_id, member.user_id, update_id)
    return Response(status_code=204)
