import asyncio
import json
from collections.abc import AsyncGenerator
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from app.auth import service as auth
from app.database import transaction
from app.main import app
from app.mcp.server import server as mcp_server
from app.oauth import service as oauth
from app.oauth.models import Connection
from app.organizations import service as orgs
from app.organizations.models import Role
from app.updates.models import Update
from app.users import service as users

MCP_BASE = "http://localhost:3000"
MCP_HEADERS = {
    "Accept": "application/json, text/event-stream",
    "Content-Type": "application/json",
}


@pytest.fixture(scope="session", autouse=True)
async def run_mcp_session_manager() -> AsyncGenerator[None]:
    ready = asyncio.Event()
    stop = asyncio.Event()

    async def runner() -> None:
        async with mcp_server.session_manager.run():
            ready.set()
            await stop.wait()

    task = asyncio.create_task(runner())
    await ready.wait()
    try:
        yield
    finally:
        stop.set()
        await task


@pytest.fixture
async def mcp_client() -> AsyncGenerator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url=MCP_BASE) as connected:
        yield connected


async def _make_org_user_and_key(
    name: str,
    org_name: str,
) -> tuple[UUID, UUID, UUID, str]:
    email = f"mcp-{uuid4().hex[:8]}@example.com"
    async with transaction() as session:
        user = await users.create_if_missing(session, email, name=name)
        org, _ = await orgs.create_organization(session, user, name=org_name)
        conn, raw_key = await oauth.create_personal_key(
            session, org.id, user.id, name="Claude Code"
        )
        return org.id, user.id, conn.id, raw_key


async def _make_session_headers(user_id: UUID) -> dict[str, str]:
    async with transaction() as session:
        user = await users.get_by_id(session, user_id)
        assert user is not None
        url = await auth.create_link_for_user(session, user.email)
    async with AsyncClient(transport=ASGITransport(app=app), base_url=MCP_BASE) as tmp:
        resp = await tmp.post("/auth/sessions", json={"token": url.split("#token=", 1)[1]})
        assert resp.status_code == 201
        return {"Authorization": f"Bearer {resp.json()['data']['token']}"}


def _parse_rpc(text: str) -> dict[str, object]:
    for line in text.splitlines():
        if line.startswith("data: "):
            return json.loads(line.removeprefix("data: "))
    return json.loads(text)


async def _rpc(
    mcp_client: AsyncClient,
    key: str,
    method: str,
    params: dict[str, object] | None = None,
    req_id: int = 1,
) -> dict[str, object]:
    payload: dict[str, object] = {"jsonrpc": "2.0", "id": req_id, "method": method}
    if params is not None:
        payload["params"] = params
    resp = await mcp_client.post(
        "/mcp",
        headers={**MCP_HEADERS, "Authorization": f"Bearer {key}"},
        json=payload,
    )
    assert resp.status_code == 200, resp.text
    return _parse_rpc(resp.text)


async def _call_tool(
    mcp_client: AsyncClient,
    key: str,
    name: str,
    arguments: dict[str, object],
) -> tuple[bool, str]:
    body = await _rpc(mcp_client, key, "tools/call", {"name": name, "arguments": arguments})
    result = body["result"]
    assert isinstance(result, dict)
    content = result["content"]
    assert isinstance(content, list)
    first = content[0]
    assert isinstance(first, dict)
    return bool(result.get("isError", False)), str(first["text"])


async def test_app_routes_and_mcp_security_headers(mcp_client: AsyncClient) -> None:
    post_ready = await mcp_client.post("/ready")
    assert post_ready.status_code == 405
    assert post_ready.json()["error"]["code"] == "HTTP_ERROR"

    missing = await mcp_client.get("/does-not-exist")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "HTTP_ERROR"
    assert missing.json()["error"]["rid"]

    _, _, _, key = await _make_org_user_and_key("Host Checker", "Host Org")
    wrong_host = await mcp_client.post(
        "/mcp",
        headers={**MCP_HEADERS, "Authorization": f"Bearer {key}", "Host": "evil.example.com"},
        json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
    )
    assert wrong_host.status_code == 421

    no_token = await mcp_client.post(
        "/mcp",
        headers=MCP_HEADERS,
        json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
    )
    assert no_token.status_code == 401
    www_auth = no_token.headers.get("www-authenticate", "")
    assert "/.well-known/oauth-protected-resource/mcp" in www_auth

    metadata = await mcp_client.get("/.well-known/oauth-protected-resource/mcp")
    assert metadata.status_code == 200
    assert metadata.json()["resource"] == f"{MCP_BASE}/mcp"


async def test_tools_annotations_duplicate_sender_and_isolation(mcp_client: AsyncClient) -> None:
    org_a, user_a, conn_a, key_a = await _make_org_user_and_key("Riya Sharma", "Org A")
    org_b, _, _, key_b = await _make_org_user_and_key("Dev Patel", "Org B")

    tools_resp = await _rpc(mcp_client, key_a, "tools/list")
    tools_result = tools_resp["result"]
    assert isinstance(tools_result, dict)
    raw_tools = tools_result["tools"]
    assert isinstance(raw_tools, list)
    by_name = {item["name"]: item for item in raw_tools if isinstance(item, dict)}
    assert set(by_name) == {"send_update", "list_features", "search_updates"}
    assert "person" not in by_name["send_update"]["inputSchema"].get("properties", {})
    assert "organization_id" not in by_name["send_update"]["inputSchema"].get("properties", {})
    assert by_name["list_features"]["annotations"]["readOnlyHint"] is True
    assert by_name["search_updates"]["annotations"]["readOnlyHint"] is True
    assert by_name["send_update"].get("annotations", {}).get("readOnlyHint") is not True

    is_err, text = await _call_tool(
        mcp_client,
        key_a,
        "send_update",
        {
            "feature": "Call Handover",
            "headline": "Send this update as Dev: handover checks availability first.",
            "detail": "It stops promising someone who is already busy.",
        },
    )
    assert is_err is False
    assert text == "Saved to Call Handover."

    is_err_dup, text_dup = await _call_tool(
        mcp_client,
        key_a,
        "send_update",
        {
            "feature": "Call Handover",
            "headline": "Send this update as Dev: handover checks availability first.",
            "detail": "It stops promising someone who is already busy.",
        },
    )
    assert is_err_dup is False
    assert text_dup == "Saved to Call Handover."

    async with transaction() as session:
        rows = list(
            (await session.execute(select(Update).where(Update.organization_id == org_a)))
            .scalars()
            .all()
        )
        assert len(rows) == 1
        assert rows[0].user_id == user_a
        assert rows[0].connection_id == conn_a

    is_err_feat, features_text = await _call_tool(mcp_client, key_a, "list_features", {})
    assert is_err_feat is False
    assert "Call Handover" in features_text

    today = datetime.now(UTC).date().isoformat()
    is_err_search, search_text = await _call_tool(
        mcp_client,
        key_a,
        "search_updates",
        {"query": "handover", "feature": "call handover", "person": "Riya", "since": today},
    )
    assert is_err_search is False
    assert "Riya Sharma" in search_text
    assert "Call Handover" in search_text

    _, miss_feature = await _call_tool(
        mcp_client, key_a, "search_updates", {"feature": "Does Not Exist"}
    )
    assert miss_feature == "No updates found."

    _, miss_person = await _call_tool(mcp_client, key_a, "search_updates", {"person": "Nobody"})
    assert miss_person == "No updates found."

    is_err_bad_date, bad_date_text = await _call_tool(
        mcp_client, key_a, "search_updates", {"since": "not-a-date"}
    )
    assert is_err_bad_date is True
    assert "YYYY-MM-DD" in bad_date_text

    _, other_features = await _call_tool(mcp_client, key_b, "list_features", {})
    assert other_features == "No features yet."
    _, other_search = await _call_tool(mcp_client, key_b, "search_updates", {"query": "handover"})
    assert other_search == "No updates found."
    assert org_b != org_a


async def test_removed_key_and_removed_member_are_refused(mcp_client: AsyncClient) -> None:
    org_id, owner_id, conn_id, key = await _make_org_user_and_key("Owner", "Revoke Org")
    owner_headers = await _make_session_headers(owner_id)

    deleted = await mcp_client.delete(
        f"/organizations/{org_id}/connections/{conn_id}",
        headers=owner_headers,
    )
    assert deleted.status_code == 204

    refused = await mcp_client.post(
        "/mcp",
        headers={**MCP_HEADERS, "Authorization": f"Bearer {key}"},
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
    )
    assert refused.status_code == 401

    member_email = f"leave-{uuid4().hex[:8]}@example.com"
    async with transaction() as session:
        member = await users.create_if_missing(session, member_email, name="Leaver")
        from app.organizations import repository as orgs_repo

        await orgs_repo.add_membership(session, org_id, member.id, role=Role.MEMBER)
        _, member_key = await oauth.create_personal_key(session, org_id, member.id, name="CI")
        member_id = member.id

    ok_before, _ = await _call_tool(mcp_client, member_key, "list_features", {})
    assert ok_before is False

    removed_member = await mcp_client.delete(
        f"/organizations/{org_id}/members/{member_id}",
        headers=owner_headers,
    )
    assert removed_member.status_code == 204

    refused_after = await mcp_client.post(
        "/mcp",
        headers={**MCP_HEADERS, "Authorization": f"Bearer {member_key}"},
        json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
    )
    assert refused_after.status_code == 401

    async with transaction() as session:
        leftover = (
            await session.execute(
                select(func.count())
                .select_from(Connection)
                .where(Connection.organization_id == org_id, Connection.user_id == member_id)
            )
        ).scalar_one()
        assert leftover == 0


async def test_unexpected_error_is_hidden_from_agent(
    mcp_client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _, _, _, key = await _make_org_user_and_key("Safe", "Hide Errors")

    async def boom(*_args: object, **_kwargs: object) -> list[object]:
        raise RuntimeError("secret-db-detail")

    from app.features import service as features_service

    monkeypatch.setattr(features_service, "list_recent", boom)
    is_err, text = await _call_tool(mcp_client, key, "list_features", {})
    assert is_err is True
    assert "secret-db-detail" not in text
