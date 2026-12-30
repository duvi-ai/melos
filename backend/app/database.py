from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

import asyncpg
from fastapi import Depends
from sqlalchemy import DateTime, ForeignKeyConstraint, UniqueConstraint, func
from sqlalchemy.engine import make_url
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


@asynccontextmanager
async def listen(channel: str, hear: Callable[[str], None]) -> AsyncGenerator[asyncpg.Connection]:
    address = make_url(get_settings().database_url).set(drivername="postgresql")
    connection = await asyncpg.connect(address.render_as_string(hide_password=False))
    try:
        await connection.add_listener(channel, lambda _connection, _pid, _name, text: hear(text))
        yield connection
    finally:
        await connection.close()


class Base(DeclarativeBase):
    pass


class Timestamped:
    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=func.uuidv7())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


def unique_in_organization(table: str) -> UniqueConstraint:
    return UniqueConstraint("organization_id", "id", name=f"uq_{table}_org_id")


def link_in_organization(
    table: str,
    column: str,
    parent: str,
    *,
    ondelete: Literal["CASCADE", "RESTRICT", "SET NULL"],
    use_alter: bool = False,
) -> ForeignKeyConstraint:
    return ForeignKeyConstraint(
        ["organization_id", column],
        [f"{parent}.organization_id", f"{parent}.id"],
        name=f"fk_{table}_{column.removesuffix('_id')}",
        ondelete=f"SET NULL ({column})" if ondelete == "SET NULL" else ondelete,
        use_alter=use_alter,
    )


async def get_session() -> AsyncGenerator[AsyncSession]:
    async with transaction() as session:
        yield session


Session = Annotated[AsyncSession, Depends(get_session, scope="function")]
