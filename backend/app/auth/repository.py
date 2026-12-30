from datetime import timedelta
from uuid import UUID, uuid4

from sqlalchemy import delete, func, or_, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import LoginLink, UserSession
from app.users.models import User


async def lock_email(session: AsyncSession, email: str) -> None:
    await session.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:email, 0))"),
        {"email": email},
    )


async def count_recent_links(session: AsyncSession, email: str) -> int:
    result = await session.execute(
        select(func.count())
        .select_from(LoginLink)
        .where(
            LoginLink.email == email,
            LoginLink.created_at >= func.now() - text("interval '1 hour'"),
        )
    )
    return int(result.scalar_one())


async def insert_link(
    session: AsyncSession,
    email: str,
    *,
    token_hash: str | None = None,
    minutes_valid: int | None = None,
) -> LoginLink:
    link = LoginLink(id=uuid4(), email=email, token_hash=token_hash)
    session.add(link)
    await session.flush()
    if minutes_valid is not None:
        result = await session.execute(
            update(LoginLink)
            .where(LoginLink.id == link.id)
            .values(expires_at=func.now() + func.make_interval(0, 0, 0, 0, 0, minutes_valid))
            .returning(LoginLink)
        )
        return result.scalar_one()
    return link


async def get_link(session: AsyncSession, link_id: UUID) -> LoginLink | None:
    result = await session.execute(select(LoginLink).where(LoginLink.id == link_id))
    return result.scalar_one_or_none()


async def set_link_token(
    session: AsyncSession,
    link_id: UUID,
    *,
    token_hash: str,
    minutes_valid: int,
) -> LoginLink | None:
    result = await session.execute(
        update(LoginLink)
        .where(LoginLink.id == link_id, LoginLink.used_at.is_(None))
        .values(
            token_hash=token_hash,
            expires_at=func.now() + func.make_interval(0, 0, 0, 0, 0, minutes_valid),
            updated_at=func.now(),
        )
        .returning(LoginLink)
    )
    return result.scalar_one_or_none()


async def consume_link(session: AsyncSession, token_hash: str) -> str | None:
    result = await session.execute(
        update(LoginLink)
        .where(
            LoginLink.token_hash == token_hash,
            LoginLink.used_at.is_(None),
            LoginLink.expires_at > func.now(),
        )
        .values(used_at=func.now(), updated_at=func.now())
        .returning(LoginLink.email)
    )
    return result.scalar_one_or_none()


async def insert_session(
    session: AsyncSession,
    *,
    user_id: UUID,
    token_hash: str,
    days_valid: int,
) -> UserSession:
    created = await session.execute(select(func.now() + timedelta(days=days_valid)))
    expires_at = created.scalar_one()
    row = UserSession(
        id=uuid4(),
        user_id=user_id,
        token_hash=token_hash,
        expires_at=expires_at,
    )
    session.add(row)
    await session.flush()
    return row


async def get_active_session_user(
    session: AsyncSession,
    token_hash: str,
) -> tuple[UserSession, User, bool] | None:
    should_touch = or_(
        UserSession.last_used_at.is_(None),
        UserSession.last_used_at < func.now() - text("interval '1 hour'"),
    )
    result = await session.execute(
        select(UserSession, User, should_touch)
        .join(User, User.id == UserSession.user_id)
        .where(
            UserSession.token_hash == token_hash,
            UserSession.expires_at > func.now(),
        )
    )
    row = result.one_or_none()
    if row is None:
        return None
    return row[0], row[1], bool(row[2])


async def touch_session(session: AsyncSession, session_id: UUID) -> None:
    await session.execute(
        update(UserSession)
        .where(
            UserSession.id == session_id,
            or_(
                UserSession.last_used_at.is_(None),
                UserSession.last_used_at < func.now() - text("interval '1 hour'"),
            ),
        )
        .values(last_used_at=func.now(), updated_at=func.now())
    )


async def delete_session_by_hash(session: AsyncSession, token_hash: str) -> None:
    await session.execute(delete(UserSession).where(UserSession.token_hash == token_hash))


async def delete_sessions_for_user(session: AsyncSession, user_id: UUID) -> None:
    await session.execute(delete(UserSession).where(UserSession.user_id == user_id))
