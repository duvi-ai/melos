from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response

from app.bell import service as bell
from app.bell.schemas import BellEntryOut, BellOut, BellPostOut
from app.database import Session
from app.organizations import service as orgs
from app.organizations.dependencies import CurrentMember
from app.schemas import Data
from app.users.schemas import PersonOut

router = APIRouter(tags=["bell"])


@router.get("/organizations/{organization_id}/bell")
async def read_bell(
    session: Session,
    member: CurrentMember,
    offset_id: UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
) -> Data[BellOut]:
    rows, has_more, next_offset_id = await bell.list_page(
        session, member.organization_id, member.user_id, offset_id=offset_id, limit=limit
    )
    return Data(
        data=BellOut(
            entries=[
                BellEntryOut(
                    id=comment.id,
                    thread_id=comment.parent_id or comment.id,
                    author=PersonOut.model_validate(author),
                    text=comment.text,
                    is_reply=comment.parent_id is not None,
                    created_at=comment.created_at,
                    post=BellPostOut(
                        id=post.id, topic=post.topic, is_own=post.user_id == member.user_id
                    ),
                )
                for comment, author, post in rows
            ],
            opened_at=member.bell_opened_at,
            has_more=has_more,
            next_offset_id=next_offset_id,
        )
    )


@router.post("/organizations/{organization_id}/bell/opened", status_code=204)
async def open_bell(session: Session, member: CurrentMember) -> Response:
    await orgs.open_bell(session, member.organization_id, member.user_id)
    return Response(status_code=204)
