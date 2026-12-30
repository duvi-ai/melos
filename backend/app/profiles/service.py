from uuid import UUID

from app.database import AsyncSession
from app.errors import AppError
from app.organizations import service as orgs
from app.profiles import repository as profiles_repo
from app.profiles.models import VoiceSample

MAX_SAMPLES = 5


async def list_samples(
    session: AsyncSession, organization_id: UUID, user_id: UUID
) -> list[VoiceSample]:
    return await profiles_repo.list_samples(session, organization_id, user_id)


async def add_sample(
    session: AsyncSession, organization_id: UUID, user_id: UUID, text: str
) -> VoiceSample:
    await orgs.lock_member(session, organization_id, user_id)
    if await profiles_repo.count_samples(session, organization_id, user_id) >= MAX_SAMPLES:
        raise AppError("TOO_MANY_VOICE_SAMPLES", "Five is the most. Delete one first.", 409)
    return await profiles_repo.add_sample(session, organization_id, user_id, text)


async def update_sample(
    session: AsyncSession, organization_id: UUID, user_id: UUID, sample_id: UUID, text: str
) -> VoiceSample:
    sample = await profiles_repo.update_sample(session, organization_id, user_id, sample_id, text)
    if sample is None:
        raise AppError("VOICE_SAMPLE_NOT_FOUND", "This is already deleted", 404)
    return sample


async def delete_sample(
    session: AsyncSession, organization_id: UUID, user_id: UUID, sample_id: UUID
) -> None:
    if not await profiles_repo.delete_sample(session, organization_id, user_id, sample_id):
        raise AppError("VOICE_SAMPLE_NOT_FOUND", "This is already deleted", 404)
