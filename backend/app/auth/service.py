import hashlib
import secrets
from datetime import datetime
from uuid import UUID

from app.auth import repository as auth_repo
from app.config import get_settings
from app.database import AsyncSession, transaction
from app.errors import AppError
from app.jobs import service as jobs
from app.users import service as users
from app.users.models import User

MAIL_SIGN_IN_KIND = "mail.sign_in"
MAX_LINKS_PER_HOUR = 5
LINK_MINUTES = 15
SESSION_DAYS = 30


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def build_sign_in_url(token: str) -> str:
    return f"{get_settings().public_url}/sign-in/link#token={token}"


async def _is_first_owner(session: AsyncSession, email: str) -> bool:
    return email == get_settings().owner_email and not await users.any_exist(session)


async def request_link(session: AsyncSession, email: str) -> None:
    normalized = users.normalize_email(email)
    await auth_repo.lock_email(session, normalized)
    recent = await auth_repo.count_recent_links(session, normalized)
    if recent >= MAX_LINKS_PER_HOUR:
        raise AppError(
            "TOO_MANY_LINKS",
            "Too many sign-in links requested. Try again later.",
            429,
        )
    link = await auth_repo.insert_link(session, normalized)
    await jobs.add(session, MAIL_SIGN_IN_KIND, payload={"link_id": str(link.id)})


async def prepare_link_email(session: AsyncSession, link_id: UUID) -> tuple[str, str] | None:
    link = await auth_repo.get_link(session, link_id)
    if link is None or link.used_at is not None:
        return None
    user = await users.get_by_email(session, link.email)
    if user is None and not await _is_first_owner(session, link.email):
        return None
    token = secrets.token_urlsafe(32)
    updated = await auth_repo.set_link_token(
        session,
        link.id,
        token_hash=hash_token(token),
        minutes_valid=LINK_MINUTES,
    )
    if updated is None:
        return None
    return link.email, build_sign_in_url(token)


async def create_link_for_user(session: AsyncSession, email: str) -> str:
    token = secrets.token_urlsafe(32)
    await auth_repo.insert_link(
        session,
        users.normalize_email(email),
        token_hash=hash_token(token),
        minutes_valid=LINK_MINUTES,
    )
    return build_sign_in_url(token)


async def create_session_from_link(
    session: AsyncSession,
    token: str,
) -> tuple[str, datetime, User]:
    email = await auth_repo.consume_link(session, hash_token(token))
    if email is None:
        raise AppError("LINK_EXPIRED", "This sign-in link has expired or was already used", 410)
    user = await users.get_by_email(session, email)
    if user is None and await _is_first_owner(session, email):
        user = await users.create_if_missing(session, email)
    if user is None:
        raise AppError("LINK_EXPIRED", "This sign-in link has expired or was already used", 410)
    session_token, expires_at = await create_session_for_user(session, user.id)
    return session_token, expires_at, user


async def authenticate(token: str) -> User:
    async with transaction() as session:
        found = await auth_repo.get_active_session_user(session, hash_token(token))
        if found is None:
            raise AppError("UNAUTHORIZED", "Sign in to continue", 401)
        user_session, user, should_touch = found
        if should_touch:
            await auth_repo.touch_session(session, user_session.id)
        return user


async def sign_out(session: AsyncSession, token: str) -> None:
    await auth_repo.delete_session_by_hash(session, hash_token(token))


async def create_session_for_user(session: AsyncSession, user_id: UUID) -> tuple[str, datetime]:
    session_token = secrets.token_urlsafe(32)
    user_session = await auth_repo.insert_session(
        session,
        user_id=user_id,
        token_hash=hash_token(session_token),
        days_valid=SESSION_DAYS,
    )
    return session_token, user_session.expires_at


async def end_user_sessions(session: AsyncSession, user_id: UUID) -> None:
    await auth_repo.delete_sessions_for_user(session, user_id)


async def clean(session: AsyncSession) -> None:
    await auth_repo.delete_expired(session)
