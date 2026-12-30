from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID

from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from app.database import AsyncSession, transaction
from app.errors import AppError
from app.features import service as features
from app.features.schemas import FeatureName
from app.oauth import service as oauth
from app.organizations import service as orgs
from app.schemas import Day, Text
from app.search import service as search
from app.updates import service as updates
from app.updates.schemas import Detail, Headline

NOTHING_FOUND = "No updates found."

SEND_UPDATE = """\
Tell the organization what was finished, in one or two plain sentences. Everyone in the \
organization can read it.

Send: finished work, a decision and why, a problem and how it ended.
Leave out: code, passwords and keys, customer names, private numbers.

Good: "Call handover now checks who is free before it promises a person."
Bad: "Fixed bug in handover.js for Acme, see the attached log."

Call it once when something is finished, not while you work."""

LIST_FEATURES = "The names of the features in use, most recently used first, at most 100."

SEARCH_UPDATES = """\
Find what anyone in the organization finished, at most 20. With a query, by its words and its \
meaning, best first. Without one, newest first."""


@asynccontextmanager
async def _connection() -> AsyncGenerator[tuple[AsyncSession, oauth.Connection]]:
    token = get_access_token()
    if token is None or token.subject is None:
        raise ToolError("Connect to Melos again")
    try:
        async with transaction() as session:
            yield session, await oauth.get_connection(session, UUID(token.subject))
    except AppError as error:
        raise ToolError(error.message) from error


async def send_update(
    feature: Annotated[
        FeatureName,
        Field(description="The feature's name. Use one from list_features if it fits"),
    ],
    headline: Annotated[Headline, Field(description="One plain sentence")],
    detail: Annotated[Detail, Field(description="One or two more sentences")] = "",
) -> str:
    async with _connection() as (session, connection):
        _, sent_to = await updates.send(
            session, connection, feature=feature, headline=headline, detail=detail
        )
        return f"Saved to {sent_to.name}."


async def list_features() -> str:
    async with _connection() as (session, connection):
        rows = await features.list_recent(session, connection.organization_id)
        return "\n".join(row.name for row in rows) or "No features yet."


async def search_updates(
    query: Annotated[Text, Field(description="What to look for", max_length=160)] = "",
    feature: Annotated[Text, Field(description="A name from list_features", max_length=60)] = "",
    person: Annotated[Text, Field(description="A name, or a part of one", max_length=80)] = "",
    since: Annotated[Day | None, Field(description="The first day, as YYYY-MM-DD")] = None,
) -> str:
    question = await search.read_question(query) if query else None
    async with _connection() as (session, connection):
        filters = await updates.read_filters(
            session, connection.organization_id, feature=feature, person=person, from_day=since
        )
        found, _, _ = await search.list_page(
            session,
            connection.organization_id,
            question,
            filters,
            limit=search.MOST_FOUND,
        )
        zone = await orgs.get_time_zone(session, connection.organization_id)
        return (
            "\n".join(
                f"{update.created_at.astimezone(zone):%Y-%m-%d} | {sender.name}"
                f" | {about.name}: {update.headline} {update.detail}".rstrip()
                for update, about, sender in found
            )
            or NOTHING_FOUND
        )
