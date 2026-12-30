from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated, Any
from uuid import UUID, uuid4

from fastapi import Depends
from sqlalchemy import DateTime, event, func
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.orm import Session as SyncSession

from app.config import get_settings
from app.events.service import clear_pending_signals, flush_signals, mark_signals_ready

engine = create_async_engine(get_settings().database_url, pool_pre_ping=True)
_session_maker = async_sessionmaker(engine, expire_on_commit=False)


@event.listens_for(SyncSession, "after_commit")
def _after_commit(sync_session: Any) -> None:
    mark_signals_ready(sync_session)


@event.listens_for(SyncSession, "after_rollback")
def _after_rollback(sync_session: Any) -> None:
    clear_pending_signals(sync_session)


@asynccontextmanager
async def transaction() -> AsyncGenerator[AsyncSession]:
    async with _session_maker() as session:
        async with session.begin():
            yield session
        await flush_signals(session)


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
