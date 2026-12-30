from uuid import UUID, uuid4

from sqlalchemy import func, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.users.models import User


async def is_valid_time_zone(session: AsyncSession, time_zone: str) -> bool:
    result = await session.execute(
        text("SELECT 1 FROM pg_timezone_names WHERE name = :time_zone LIMIT 1"),
        {"time_zone": time_zone},
    )
    return result.scalar_one_or_none() is not None


async def get_by_id(session: AsyncSession, user_id: UUID) -> User | None:
    result = await session.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


async def get_by_email(session: AsyncSession, email: str) -> User | None:
    result = await session.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()


async def insert_if_missing(
    session: AsyncSession,
    *,
    email: str,
    name: str,
    time_zone: str = "UTC",
) -> User:
    statement = (
        insert(User)
        .values(id=uuid4(), email=email, name=name, time_zone=time_zone)
        .on_conflict_do_nothing(index_elements=["email"])
        .returning(User)
    )
    created = (await session.execute(statement)).scalar_one_or_none()
    if created is not None:
        return created
    existing = await get_by_email(session, email)
    if existing is None:
        raise RuntimeError("User disappeared after insert conflict")
    return existing


async def update_user(
    session: AsyncSession,
    user_id: UUID,
    *,
    name: str | None = None,
    time_zone: str | None = None,
) -> User | None:
    values: dict[str, object] = {"updated_at": func.now()}
    if name is not None:
        values["name"] = name
    if time_zone is not None:
        values["time_zone"] = time_zone
    result = await session.execute(
        update(User).where(User.id == user_id).values(**values).returning(User)
    )
    return result.scalar_one_or_none()
