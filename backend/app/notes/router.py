from uuid import UUID

from fastapi import APIRouter, Response

from app.database import Session
from app.notes import service as notes
from app.notes.schemas import NoteIn, NoteListOut, NoteOut
from app.organizations.dependencies import CurrentMember
from app.schemas import Data

router = APIRouter(tags=["notes"])


@router.get("/organizations/{organization_id}/notes")
async def list_notes(session: Session, member: CurrentMember) -> Data[NoteListOut]:
    rows = await notes.list_notes(session, member.organization_id, member.user_id)
    return Data(data=NoteListOut(notes=[NoteOut.model_validate(row) for row in rows]))


@router.post("/organizations/{organization_id}/notes", status_code=201)
async def create_note(session: Session, member: CurrentMember, body: NoteIn) -> Data[NoteOut]:
    note = await notes.add_note(session, member.organization_id, member.user_id, body.text)
    return Data(data=NoteOut.model_validate(note))


@router.patch("/organizations/{organization_id}/notes/{note_id}")
async def patch_note(
    session: Session, member: CurrentMember, note_id: UUID, body: NoteIn
) -> Data[NoteOut]:
    note = await notes.update_note(
        session, member.organization_id, member.user_id, note_id, body.text
    )
    return Data(data=NoteOut.model_validate(note))


@router.delete("/organizations/{organization_id}/notes/{note_id}", status_code=204)
async def delete_note(session: Session, member: CurrentMember, note_id: UUID) -> Response:
    await notes.delete_note(session, member.organization_id, member.user_id, note_id)
    return Response(status_code=204)
