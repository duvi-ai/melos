import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.routing import Route

from app.auth.router import router as auth_router
from app.bell.router import router as bell_router
from app.chat.router import router as chat_router
from app.clients import redis, sentry
from app.comments.router import router as comments_router
from app.database import engine
from app.errors import install_error_handlers
from app.events.router import router as events_router
from app.features.router import router as features_router
from app.health.router import router as health_router
from app.jobs import registry
from app.launches.router import router as launches_router
from app.mcp.server import mcp_app
from app.mcp.server import server as mcp_server
from app.notes.router import router as notes_router
from app.oauth.router import router as oauth_router
from app.oauth.routes import oauth_routes
from app.organizations.router import router as organizations_router
from app.posts.router import router as posts_router
from app.profiles.router import router as profiles_router
from app.request_id import RequestId
from app.updates.router import router as updates_router
from app.users.router import router as users_router

logging.basicConfig(level=logging.INFO)
sentry.start("api")
registry.load_handlers()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
    async with mcp_server.session_manager.run():
        yield
    await redis.close()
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
app.include_router(posts_router)
app.include_router(launches_router)
app.include_router(comments_router)
app.include_router(bell_router)
app.include_router(profiles_router)
app.include_router(notes_router)
app.include_router(chat_router)
app.include_router(oauth_router)

app.router.routes.extend(oauth_routes)
for route in mcp_app.routes:
    if isinstance(route, Route):
        app.router.routes.append(Route(route.path, endpoint=mcp_app))
