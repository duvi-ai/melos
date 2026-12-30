from uuid import UUID

from app.database import AsyncSession
from app.errors import AppError
from app.users import repository as users_repo
from app.users.models import User

TIME_ZONE_ALIASES: dict[str, str] = {
    "Africa/Asmera": "Africa/Asmara",
    "America/Buenos_Aires": "America/Argentina/Buenos_Aires",
    "America/Catamarca": "America/Argentina/Catamarca",
    "America/Cordoba": "America/Argentina/Cordoba",
    "America/Godthab": "America/Nuuk",
    "America/Indianapolis": "America/Indiana/Indianapolis",
    "America/Jujuy": "America/Argentina/Jujuy",
    "America/Louisville": "America/Kentucky/Louisville",
    "America/Mendoza": "America/Argentina/Mendoza",
    "Asia/Calcutta": "Asia/Kolkata",
    "Asia/Chongqing": "Asia/Shanghai",
    "Asia/Harbin": "Asia/Shanghai",
    "Asia/Kashgar": "Asia/Urumqi",
    "Asia/Katmandu": "Asia/Kathmandu",
    "Asia/Rangoon": "Asia/Yangon",
    "Asia/Saigon": "Asia/Ho_Chi_Minh",
    "Atlantic/Faeroe": "Atlantic/Faroe",
    "Europe/Kiev": "Europe/Kyiv",
    "Europe/Uzhgorod": "Europe/Kyiv",
    "Europe/Zaporozhye": "Europe/Kyiv",
    "Pacific/Enderbury": "Pacific/Kanton",
    "Pacific/Ponape": "Pacific/Pohnpei",
    "Pacific/Truk": "Pacific/Chuuk",
}


def normalize_time_zone(time_zone: str) -> str:
    cleaned = time_zone.strip()
    return TIME_ZONE_ALIASES.get(cleaned, cleaned)


def normalize_email(email: str) -> str:
    return email.strip().lower()


async def get_by_id(session: AsyncSession, user_id: UUID) -> User | None:
    return await users_repo.get_by_id(session, user_id)


async def get_by_email(session: AsyncSession, email: str) -> User | None:
    return await users_repo.get_by_email(session, normalize_email(email))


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


async def is_valid_time_zone(session: AsyncSession, time_zone: str) -> bool:
    return await users_repo.is_valid_time_zone(session, normalize_time_zone(time_zone))


async def update_me(
    session: AsyncSession,
    user_id: UUID,
    *,
    name: str | None = None,
    time_zone: str | None = None,
) -> User:
    normalized_tz = normalize_time_zone(time_zone) if time_zone is not None else None
    if normalized_tz is not None and not await is_valid_time_zone(session, normalized_tz):
        raise AppError("VALIDATION_FAILED", "time_zone must be a valid IANA time zone", 422)
    updated = await users_repo.update_user(session, user_id, name=name, time_zone=normalized_tz)
    if updated is None:
        raise AppError("UNAUTHORIZED", "Sign in to continue", 401)
    return updated
