from collections.abc import Sequence
from datetime import UTC, date, datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from app.database import AsyncSession
from app.errors import AppError
from app.users import repository as users_repo
from app.users.models import User


def normalize_email(email: str) -> str:
    return email.strip().lower()


async def get_by_id(session: AsyncSession, user_id: UUID) -> User | None:
    return await users_repo.get_by_id(session, user_id)


async def get_by_ids(session: AsyncSession, user_ids: Sequence[UUID]) -> dict[UUID, User]:
    if not user_ids:
        return {}
    return {user.id: user for user in await users_repo.list_by_ids(session, user_ids)}


async def read_today(session: AsyncSession, user_id: UUID) -> date:
    person = await users_repo.get_by_id(session, user_id)
    return datetime.now(ZoneInfo(person.time_zone) if person else UTC).date()


async def get_by_email(session: AsyncSession, email: str) -> User | None:
    return await users_repo.get_by_email(session, normalize_email(email))


async def any_exist(session: AsyncSession) -> bool:
    return await users_repo.any_exist(session)


async def create_if_missing(
    session: AsyncSession,
    email: str,
    *,
    name: str | None = None,
    time_zone: str = "UTC",
) -> User:
    normalized = normalize_email(email)
    fallback_name = (name or normalized.split("@", 1)[0]).strip()[:80] or "User"
    return await users_repo.insert_if_missing(
        session,
        email=normalized,
        name=fallback_name,
        time_zone=time_zone,
    )


async def update_me(
    session: AsyncSession,
    user_id: UUID,
    *,
    name: str | None = None,
    time_zone: str | None = None,
) -> User:
    updated = await users_repo.update_user(session, user_id, name=name, time_zone=time_zone)
    if updated is None:
        raise AppError("UNAUTHORIZED", "Sign in to continue", 401)
    return updated
