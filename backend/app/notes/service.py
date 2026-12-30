from uuid import UUID

from app.database import AsyncSession
from app.errors import AppError
from app.events import service as events
from app.notes import repository as notes_repo
from app.notes.models import Note
from app.organizations import service as orgs

MAX_NOTES = 100


async def list_notes(session: AsyncSession, organization_id: UUID, user_id: UUID) -> list[Note]:
    return await notes_repo.list_notes(session, organization_id, user_id)


async def add_note(session: AsyncSession, organization_id: UUID, user_id: UUID, text: str) -> Note:
    await orgs.lock_member(session, organization_id, user_id)
    if await notes_repo.count_notes(session, organization_id, user_id) >= MAX_NOTES:
        raise AppError("TOO_MANY_NOTES", "100 notes is the most. Delete one first.", 409)
    note = await notes_repo.add_note(session, organization_id, user_id, text)
    events.tell_person(session, organization_id, user_id, "note", note.id)
    return note


async def get_note(
    session: AsyncSession, organization_id: UUID, user_id: UUID, note_id: UUID
) -> Note:
    note = await notes_repo.get_note(session, organization_id, user_id, note_id)
    if note is None:
        raise AppError("NOTE_NOT_FOUND", "This note is already deleted", 404)
    return note


async def update_note(
    session: AsyncSession, organization_id: UUID, user_id: UUID, note_id: UUID, text: str
) -> Note:
    note = await notes_repo.update_note(session, organization_id, user_id, note_id, text)
    if note is None:
        raise AppError("NOTE_NOT_FOUND", "This note is already deleted", 404)
    events.tell_person(session, organization_id, user_id, "note", note_id)
    return note


async def delete_note(
    session: AsyncSession, organization_id: UUID, user_id: UUID, note_id: UUID
) -> None:
    if not await notes_repo.delete_note(session, organization_id, user_id, note_id):
        raise AppError("NOTE_NOT_FOUND", "This note is already deleted", 404)
    events.tell_person(session, organization_id, user_id, "note", note_id)
