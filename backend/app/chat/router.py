from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response

from app.chat import service as chat
from app.chat import service_actions as actions
from app.chat import service_writing as writing
from app.chat.schemas import (
    ActionOut,
    MessageIn,
    MessageListOut,
    MessageOut,
    WritingNowOut,
    WritingOut,
)
from app.database import Session
from app.organizations import service as orgs
from app.organizations.dependencies import CurrentMember
from app.schemas import Data

router = APIRouter(tags=["chat"])


def _message(said: chat.Said) -> MessageOut:
    message = said.message
    return MessageOut(
        id=message.id,
        role=message.role,
        text=message.text,
        reply_id=message.reply_id,
        failed=said.failed,
        actions=[ActionOut.model_validate(action) for action in said.actions],
        created_at=message.created_at,
    )


@router.get("/organizations/{organization_id}/messages")
async def list_messages(
    session: Session,
    member: CurrentMember,
    offset_id: UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
) -> Data[MessageListOut]:
    rows, has_more, next_offset_id = await chat.list_page(
        session, member.organization_id, member.user_id, offset_id=offset_id, limit=limit
    )
    return Data(
        data=MessageListOut(
            messages=[_message(said) for said in rows],
            opened_at=member.chat_opened_at,
            has_more=has_more,
            next_offset_id=next_offset_id,
        )
    )


@router.post("/organizations/{organization_id}/messages", status_code=201)
async def send_message(
    session: Session, member: CurrentMember, body: MessageIn
) -> Data[MessageOut]:
    said = await chat.send(
        session,
        member.organization_id,
        member.user_id,
        text=body.text,
        post_id=body.post_id,
        send_key=body.send_key,
    )
    return Data(data=_message(said))


@router.get("/organizations/{organization_id}/messages/writing")
async def read_writing(member: CurrentMember) -> Data[WritingNowOut]:
    words = await writing.read(member.organization_id, member.user_id)
    return Data(data=WritingNowOut(writing=WritingOut.model_validate(words) if words else None))


@router.post("/organizations/{organization_id}/messages/opened", status_code=204)
async def open_chat(session: Session, member: CurrentMember) -> Response:
    await orgs.open_chat(session, member.organization_id, member.user_id)
    return Response(status_code=204)


@router.post("/organizations/{organization_id}/messages/{message_id}/retry")
async def retry_message(
    session: Session, member: CurrentMember, message_id: UUID
) -> Data[MessageOut]:
    said = await chat.retry(session, member.organization_id, member.user_id, message_id)
    return Data(data=_message(said))


@router.post("/organizations/{organization_id}/actions/{action_id}/undo")
async def undo_action(session: Session, member: CurrentMember, action_id: UUID) -> Data[ActionOut]:
    undone = await actions.undo(session, member.organization_id, member.user_id, action_id)
    return Data(data=ActionOut.model_validate(undone))
