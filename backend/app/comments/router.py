from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Query, Response

from app.comments import service as comments
from app.comments.schemas import (
    ChangeOut,
    CommentIn,
    CommentOut,
    CommentTextIn,
    ReactionKind,
    ThreadListOut,
    ThreadOut,
)
from app.database import Session
from app.organizations.dependencies import CurrentMember
from app.schemas import Data

router = APIRouter(tags=["comments"])


def _comment(said: comments.Said) -> dict[str, Any]:
    return {
        "id": said.comment.id,
        "author": said.author,
        "made_by": said.comment.made_by,
        "text": said.comment.text,
        "request_state": said.comment.request_state,
        "change": ChangeOut(action_id=said.change.id, undone_at=said.change.undone_at)
        if said.change
        else None,
        "reactions": said.reactions,
        "edited_at": said.comment.edited_at,
        "created_at": said.comment.created_at,
    }


def _thread(thread: comments.Thread) -> ThreadOut:
    comment = thread.first.comment
    return ThreadOut(
        **_comment(thread.first),
        quote=comment.quote,
        quote_start=comment.quote_start,
        version_number=comment.version_number,
        done_at=comment.done_at,
        replies=[CommentOut(**_comment(reply)) for reply in thread.replies],
    )


@router.get("/organizations/{organization_id}/posts/{post_id}/comments")
async def list_comments(
    session: Session,
    member: CurrentMember,
    post_id: UUID,
    offset_id: UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
) -> Data[ThreadListOut]:
    rows, has_more, next_offset_id = await comments.list_page(
        session,
        member.organization_id,
        member.user_id,
        post_id,
        offset_id=offset_id,
        limit=limit,
    )
    return Data(
        data=ThreadListOut(
            comments=[_thread(row) for row in rows],
            has_more=has_more,
            next_offset_id=next_offset_id,
        )
    )


@router.post("/organizations/{organization_id}/posts/{post_id}/comments", status_code=201)
async def add_comment(
    session: Session, member: CurrentMember, post_id: UUID, body: CommentIn
) -> Data[ThreadOut]:
    return Data(
        data=_thread(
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


@router.post("/organizations/{organization_id}/comments/{comment_id}/replies", status_code=201)
async def reply_to_comment(
    session: Session, member: CurrentMember, comment_id: UUID, body: CommentTextIn
) -> Data[ThreadOut]:
    return Data(
        data=_thread(
            await comments.reply(
                session, member.organization_id, member.user_id, comment_id, text=body.text
            )
        )
    )


@router.patch("/organizations/{organization_id}/comments/{comment_id}")
async def change_comment(
    session: Session, member: CurrentMember, comment_id: UUID, body: CommentTextIn
) -> Data[ThreadOut]:
    return Data(
        data=_thread(
            await comments.change_text(
                session, member.organization_id, member.user_id, comment_id, text=body.text
            )
        )
    )


@router.put("/organizations/{organization_id}/comments/{comment_id}/reactions/{kind}")
async def react_to_comment(
    session: Session, member: CurrentMember, comment_id: UUID, kind: ReactionKind
) -> Data[ThreadOut]:
    return Data(
        data=_thread(
            await comments.react(session, member.organization_id, member.user_id, comment_id, kind)
        )
    )


@router.delete("/organizations/{organization_id}/comments/{comment_id}/reactions/{kind}")
async def take_back_reaction(
    session: Session, member: CurrentMember, comment_id: UUID, kind: ReactionKind
) -> Data[ThreadOut]:
    return Data(
        data=_thread(
            await comments.take_back_reaction(
                session, member.organization_id, member.user_id, comment_id, kind
            )
        )
    )


@router.post("/organizations/{organization_id}/comments/{comment_id}/done")
async def mark_comment_done(
    session: Session, member: CurrentMember, comment_id: UUID
) -> Data[ThreadOut]:
    return Data(
        data=_thread(
            await comments.mark_done(session, member.organization_id, member.user_id, comment_id)
        )
    )


@router.post("/organizations/{organization_id}/comments/{comment_id}/reopen")
async def reopen_comment(
    session: Session, member: CurrentMember, comment_id: UUID
) -> Data[ThreadOut]:
    return Data(
        data=_thread(
            await comments.reopen(session, member.organization_id, member.user_id, comment_id)
        )
    )


@router.delete("/organizations/{organization_id}/comments/{comment_id}", status_code=204)
async def delete_comment(session: Session, member: CurrentMember, comment_id: UUID) -> Response:
    await comments.delete(session, member.organization_id, member.user_id, comment_id)
    return Response(status_code=204)
