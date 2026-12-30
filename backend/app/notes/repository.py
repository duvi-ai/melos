from uuid import UUID

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.notes.models import Note


async def list_notes(session: AsyncSession, organization_id: UUID, user_id: UUID) -> list[Note]:
    result = await session.scalars(
        select(Note)
        .where(Note.organization_id == organization_id, Note.user_id == user_id)
        .order_by(Note.created_at.desc(), Note.id.desc())
    )
    return list(result)


async def count_notes(session: AsyncSession, organization_id: UUID, user_id: UUID) -> int:
    result = await session.execute(
        select(func.count())
        .select_from(Note)
        .where(Note.organization_id == organization_id, Note.user_id == user_id)
    )
    return int(result.scalar_one())


async def add_note(session: AsyncSession, organization_id: UUID, user_id: UUID, text: str) -> Note:
    note = Note(organization_id=organization_id, user_id=user_id, text=text)
    session.add(note)
    await session.flush()
    return note


async def get_note(
    session: AsyncSession, organization_id: UUID, user_id: UUID, note_id: UUID
) -> Note | None:
    return await session.scalar(
        select(Note).where(
            Note.organization_id == organization_id,
            Note.user_id == user_id,
            Note.id == note_id,
        )
    )


async def update_note(
    session: AsyncSession, organization_id: UUID, user_id: UUID, note_id: UUID, text: str
) -> Note | None:
    result = await session.execute(
        update(Note)
        .where(
            Note.organization_id == organization_id,
            Note.user_id == user_id,
            Note.id == note_id,
        )
        .values(text=text, updated_at=func.now())
        .returning(Note)
    )
    return result.scalar_one_or_none()


async def delete_note(
    session: AsyncSession, organization_id: UUID, user_id: UUID, note_id: UUID
) -> bool:
    result = await session.execute(
        delete(Note)
        .where(
            Note.organization_id == organization_id,
            Note.user_id == user_id,
            Note.id == note_id,
        )
        .returning(Note.id)
    )
    return result.scalar_one_or_none() is not None
