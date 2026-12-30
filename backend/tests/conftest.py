import asyncio
import os
from collections.abc import AsyncGenerator, Awaitable, Callable
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

SERVER = make_url(os.environ["DATABASE_URL"])
TEST_DATABASE = f"melos_test_{uuid4().hex[:8]}"
os.environ["DATABASE_URL"] = SERVER.set(database=TEST_DATABASE).render_as_string(
    hide_password=False
)
os.environ.setdefault("REDIS_URL", "redis://127.0.0.1:6379/0")
os.environ.setdefault("PUBLIC_URL", "http://localhost:3000")
os.environ.setdefault("SMTP_HOST", "localhost")
os.environ.setdefault("SMTP_PORT", "1025")
os.environ.setdefault("MAIL_FROM", "Melos <melos@example.com>")
os.environ.setdefault("OWNER_EMAIL", "owner@example.com")

from alembic.config import Config  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402

from alembic import command  # noqa: E402
from app.main import app  # noqa: E402
from app.mcp.server import server as mcp_server  # noqa: E402


async def _run_on_server(statement: str, **values: str) -> None:
    engine = create_async_engine(SERVER, isolation_level="AUTOCOMMIT")
    async with engine.connect() as connection:
        await connection.execute(text(statement), values)
    await engine.dispose()


@pytest.fixture(scope="session", autouse=True)
async def database() -> AsyncGenerator[None]:
    await _run_on_server(f'CREATE DATABASE "{TEST_DATABASE}"')
    await asyncio.to_thread(command.upgrade, Config("alembic.ini"), "head")
    yield
    await _run_on_server(f'DROP DATABASE "{TEST_DATABASE}" WITH (FORCE)')


@pytest.fixture(scope="session", autouse=True)
async def mcp_sessions() -> AsyncGenerator[None]:
    started, ended = asyncio.Event(), asyncio.Event()

    async def run() -> None:
        async with mcp_server.session_manager.run():
            started.set()
            await ended.wait()

    running = asyncio.create_task(run())
    await started.wait()
    yield
    ended.set()
    await running


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient]:
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://localhost"
    ) as connected:
        yield connected


@pytest.fixture
def allow_connections() -> Callable[[bool], Awaitable[None]]:
    async def change(allowed: bool) -> None:
        await _run_on_server(f'ALTER DATABASE "{TEST_DATABASE}" ALLOW_CONNECTIONS {allowed}')
        if not allowed:
            await _run_on_server(
                "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = :name",
                name=TEST_DATABASE,
            )

    return change
