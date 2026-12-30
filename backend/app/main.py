import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from importlib import import_module
from pathlib import Path

from fastapi import FastAPI
from starlette.routing import Route

from app.auth.router import router as auth_router
from app.database import engine
from app.errors import install_error_handlers
from app.events import service as events
from app.events.router import router as events_router
from app.features.router import router as features_router
from app.health.router import router as health_router
from app.mcp.server import mcp_app
from app.mcp.server import server as mcp_server
from app.oauth.router import router as oauth_router
from app.oauth.routes import oauth_routes
from app.organizations.router import router as organizations_router
from app.request_id import RequestId
from app.updates.router import router as updates_router
from app.users.router import router as users_router

logging.basicConfig(level=logging.INFO)

APP = Path(__file__).parent
for path in sorted(APP.glob("*/tasks.py")):
    import_module(f"app.{path.parent.name}.tasks")


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
    async with mcp_server.session_manager.run():
        yield
    await events.close()
    await engine.dispose()


app = FastAPI(title="Melos", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(RequestId)
install_error_handlers(app)

app.include_router(health_router)
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(organizations_router)
app.include_router(events_router)
app.include_router(features_router)
app.include_router(updates_router)
app.include_router(oauth_router)

app.router.routes.extend(oauth_routes)
for route in mcp_app.routes:
    if isinstance(route, Route):
        app.router.routes.append(Route(route.path, endpoint=mcp_app))
