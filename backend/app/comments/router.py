from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response

from app.comments import service as comments
from app.comments.schemas import CommentIn, CommentListOut, CommentOut
from app.database import Session
from app.organizations.dependencies import CurrentMember
from app.schemas import Data
from app.users.schemas import PersonOut

router = APIRouter(tags=["comments"])


def _comment(row: comments.CommentRow) -> CommentOut:
    comment, author = row
    return CommentOut(
        id=comment.id,
        author=PersonOut.model_validate(author),
        text=comment.text,
        quote=comment.quote,
        quote_start=comment.quote_start,
        version_number=comment.version_number,
        done_at=comment.done_at,
        created_at=comment.created_at,
    )


@router.get("/organizations/{organization_id}/posts/{post_id}/comments")
async def list_comments(
    session: Session,
    member: CurrentMember,
    post_id: UUID,
    offset_id: UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
) -> Data[CommentListOut]:
    rows, has_more, next_offset_id = await comments.list_page(
        session,
        member.organization_id,
        member.user_id,
        post_id,
        offset_id=offset_id,
        limit=limit,
    )
    return Data(
        data=CommentListOut(
            comments=[_comment(row) for row in rows],
            has_more=has_more,
            next_offset_id=next_offset_id,
        )
    )


@router.post("/organizations/{organization_id}/posts/{post_id}/comments", status_code=201)
async def add_comment(
    session: Session, member: CurrentMember, post_id: UUID, body: CommentIn
) -> Data[CommentOut]:
    return Data(
        data=_comment(
            await comments.add(
                session,
                member.organization_id,
                member.user_id,
                post_id,
                text=body.text,
                version_number=body.version_number,
                quote=body.quote,
                quote_start=body.quote_start,
            )
        )
    )


@router.post("/organizations/{organization_id}/comments/{comment_id}/done")
async def mark_comment_done(
    session: Session, member: CurrentMember, comment_id: UUID
) -> Data[CommentOut]:
    return Data(
        data=_comment(
            await comments.mark_done(session, member.organization_id, member.user_id, comment_id)
        )
    )


@router.post("/organizations/{organization_id}/comments/{comment_id}/reopen")
async def reopen_comment(
    session: Session, member: CurrentMember, comment_id: UUID
) -> Data[CommentOut]:
    return Data(
        data=_comment(
            await comments.reopen(session, member.organization_id, member.user_id, comment_id)
        )
    )


@router.delete("/organizations/{organization_id}/comments/{comment_id}", status_code=204)
async def delete_comment(session: Session, member: CurrentMember, comment_id: UUID) -> Response:
    await comments.delete(session, member.organization_id, member.user_id, comment_id)
    return Response(status_code=204)
