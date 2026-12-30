from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import Depends
from sqlalchemy import DateTime, func
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.config import get_settings

AFTER_COMMIT = "after_commit"

engine = create_async_engine(get_settings().database_url, pool_pre_ping=True)
_begin = async_sessionmaker(engine, expire_on_commit=False).begin


def after_commit(session: AsyncSession, call: Callable[[], Awaitable[None]]) -> None:
    session.info.setdefault(AFTER_COMMIT, []).append(call)


@asynccontextmanager
async def transaction() -> AsyncGenerator[AsyncSession]:
    async with _begin() as session:
        yield session
    for call in session.info.pop(AFTER_COMMIT, []):
        await call()


class Base(DeclarativeBase):
    pass


class Timestamped:
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


async def get_session() -> AsyncGenerator[AsyncSession]:
    async with transaction() as session:
        yield session


Session = Annotated[AsyncSession, Depends(get_session, scope="function")]
