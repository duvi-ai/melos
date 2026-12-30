from collections.abc import Awaitable, Callable
from datetime import date
from uuid import UUID
from zoneinfo import ZoneInfo

from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from app.database import AsyncSession, transaction
from app.errors import AppError
from app.features import service as features
from app.mcp.server import server
from app.oauth import service as oauth
from app.organizations import service as orgs
from app.updates import service as updates

SEARCH_LIMIT = 20

SEND_UPDATE_DESCRIPTION = (
    "Tell the organization what was finished, in one or two plain sentences. "
    "Everyone in the organization can read it.\n\n"
    "Send: finished work, a decision and why, a problem and how it ended.\n"
    "Leave out: code, passwords and keys, customer names, private numbers.\n\n"
    'Good: "Call handover now checks who is free before it promises a person."\n'
    'Bad: "Fixed bug in handover.js for Acme, see the attached log."\n\n'
    "Call it once when something is finished, not while you work."
)

LIST_FEATURES_DESCRIPTION = (
    "The feature names already in use, most recently used first, at most 100. "
    "Use one of these names when calling send_update if it fits."
)

SEARCH_UPDATES_DESCRIPTION = (
    "Search what anyone in the organization finished. Optional filters: query, feature name, "
    "person name, and since day (YYYY-MM-DD). Returns at most 20 results."
)


def _caller_connection_id() -> UUID:
    token = get_access_token()
    if token is None or not token.subject:
        raise ToolError("Unauthorized")
    try:
        return UUID(token.subject)
    except ValueError:
        raise ToolError("Unauthorized") from None


async def _run_tool(action: Callable[[AsyncSession, UUID], Awaitable[str]]) -> str:
    connection_id = _caller_connection_id()
    try:
        async with transaction() as session:
            return await action(session, connection_id)
    except AppError as exc:
        raise ToolError(exc.message) from None


def _parse_since(since: str | None) -> date | None:
    if since is None:
        return None
    cleaned = since.strip()
    if not cleaned:
        return None
    try:
        return date.fromisoformat(cleaned)
    except ValueError:
        raise AppError("VALIDATION_FAILED", "since must be a day like YYYY-MM-DD", 422) from None


@server.tool(description=SEND_UPDATE_DESCRIPTION)
async def send_update(feature: str, headline: str, detail: str = "") -> str:
    async def action(session: AsyncSession, connection_id: UUID) -> str:
        connection = await oauth.get_active_connection(session, connection_id)
        saved = await updates.send(
            session,
            connection,
            feature=feature,
            headline=headline,
            detail=detail,
        )
        saved_feature = await features.get(session, connection.organization_id, saved.feature_id)
        return f"Saved to {saved_feature.name}."

    return await _run_tool(action)


@server.tool(
    description=LIST_FEATURES_DESCRIPTION,
    annotations=ToolAnnotations(read_only_hint=True),
)
async def list_features() -> str:
    async def action(session: AsyncSession, connection_id: UUID) -> str:
        connection = await oauth.get_active_connection(session, connection_id)
        rows = await features.list_recent(session, connection.organization_id)
        if not rows:
            return "No features yet."
        return "\n".join(row.name for row in rows)

    return await _run_tool(action)


@server.tool(
    description=SEARCH_UPDATES_DESCRIPTION,
    annotations=ToolAnnotations(read_only_hint=True),
)
async def search_updates(
    query: str | None = None,
    feature: str | None = None,
    person: str | None = None,
    since: str | None = None,
) -> str:
    async def action(session: AsyncSession, connection_id: UUID) -> str:
        connection = await oauth.get_active_connection(session, connection_id)
        org_id = connection.organization_id
        from_day = _parse_since(since)

        feature_ids: list[UUID] | None = None
        if feature is not None and feature.strip():
            found_feature = await features.find_by_name(session, org_id, feature)
            if found_feature is None:
                return "No updates found."
            feature_ids = [found_feature.id]

        user_ids: list[UUID] | None = None
        if person is not None and person.strip():
            members, _, _ = await orgs.list_members(
                session,
                org_id,
                query=person,
                team_id=None,
                offset_id=None,
                limit=100,
            )
            if not members:
                return "No updates found."
            user_ids = [user.id for _, user in members]

        rows, _, _ = await updates.list_page(
            session,
            org_id,
            query=query,
            feature_ids=feature_ids,
            user_ids=user_ids,
            from_day=from_day,
            limit=SEARCH_LIMIT,
        )
        if not rows:
            return "No updates found."

        org = await orgs.get_organization(session, org_id)
        tz = ZoneInfo(org.time_zone)
        lines: list[str] = []
        for row, feature_row, user in rows:
            day = row.created_at.astimezone(tz).date().isoformat()
            sender = user.name.strip() or user.email
            text = f"{day} | {sender} | {feature_row.name}: {row.headline}"
            if row.detail:
                text = f"{text} {row.detail}"
            lines.append(text)
        return "\n".join(lines)

    return await _run_tool(action)
