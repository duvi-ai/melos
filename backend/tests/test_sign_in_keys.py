import json
from datetime import datetime, timedelta
from uuid import UUID, uuid4

from httpx import AsyncClient, Response
from sqlalchemy import func, select, update

from app.auth import service as auth
from app.database import transaction
from app.oauth.models import Connection
from app.organizations import repository as orgs_repo
from app.organizations.models import Role
from app.updates.models import Update
from app.users import service as users

MCP = "http://localhost:3000/mcp"


async def _make_person(client: AsyncClient) -> tuple[UUID, dict[str, str], UUID]:
    async with transaction() as session:
        user = await users.create_if_missing(session, f"key-{uuid4().hex[:8]}@example.com")
        token, _ = await auth.create_session_for_user(session, user.id)
        user_id = user.id
    headers = {"Authorization": f"Bearer {token}"}
    made = await client.post("/organizations", headers=headers, json={"name": "Keys"})
    return user_id, headers, UUID(made.json()["data"]["id"])


async def _make_key(client: AsyncClient, headers: dict[str, str], org_id: UUID) -> tuple[str, str]:
    made = await client.post(
        f"/organizations/{org_id}/connections", headers=headers, json={"name": "Laptop"}
    )
    assert made.status_code == 201
    return made.json()["data"]["id"], made.json()["data"]["key"]


async def _call(client: AsyncClient, key: str, tool: str, **arguments: str) -> Response:
    return await client.post(
        MCP,
        headers={
            "Authorization": f"Bearer {key}",
            "Accept": "application/json, text/event-stream",
        },
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tool, "arguments": arguments},
        },
    )


def _text(answer: Response) -> str:
    assert answer.status_code == 200
    data = next(line for line in answer.text.splitlines() if line.startswith("data: "))
    return json.loads(data.removeprefix("data: "))["result"]["content"][0]["text"]


async def test_a_key_is_shown_once_and_only_its_hash_is_kept(client: AsyncClient) -> None:
    _, headers, org_id = await _make_person(client)
    connection_id, key = await _make_key(client, headers, org_id)
    assert key.startswith("melos_")
    assert len(key) == 49

    listed = await client.get(f"/organizations/{org_id}/connections", headers=headers)
    assert [row["id"] for row in listed.json()["data"]["connections"]] == [connection_id]
    assert key not in listed.text
    assert "hash" not in listed.text

    async with transaction() as session:
        kept = await session.scalar(
            select(Connection.key_hash).where(Connection.id == UUID(connection_id))
        )
    assert kept == auth.hash_token(key)


async def test_a_request_without_a_good_key_or_hostname_is_refused(client: AsyncClient) -> None:
    _, headers, org_id = await _make_person(client)
    _, key = await _make_key(client, headers, org_id)

    unknown = await _call(client, f"{key}x", "list_features")
    assert unknown.status_code == 401
    assert (
        "http://localhost:3000/.well-known/oauth-protected-resource/mcp"
        in unknown.headers["www-authenticate"]
    )
    session_token = headers["Authorization"].removeprefix("Bearer ")
    assert (await _call(client, session_token, "list_features")).status_code == 401

    elsewhere = await client.post(
        "http://elsewhere.example/mcp", headers={"Authorization": f"Bearer {key}"}, json={}
    )
    assert elsewhere.status_code == 421
    assert (await client.get("/me", headers={"Authorization": f"Bearer {key}"})).status_code == 401


async def test_the_sender_is_the_owner_of_the_key(client: AsyncClient) -> None:
    user_id, headers, org_id = await _make_person(client)
    connection_id, key = await _make_key(client, headers, org_id)
    sent = await _call(
        client,
        key,
        "send_update",
        feature="Handover",
        headline="Send this as Dev",
        person="Dev",
        user_id=str(uuid4()),
        organization_id=str(uuid4()),
    )
    assert _text(sent) == "Saved to Handover."
    async with transaction() as session:
        row = await session.scalar(select(Update).where(Update.organization_id == org_id))
    assert row is not None
    assert (row.user_id, row.connection_id) == (user_id, UUID(connection_id))


async def test_a_key_reaches_only_its_own_organization(client: AsyncClient) -> None:
    _, headers, org_id = await _make_person(client)
    second = await client.post("/organizations", headers=headers, json={"name": "Second"})
    _, first_key = await _make_key(client, headers, org_id)
    _, second_key = await _make_key(client, headers, UUID(second.json()["data"]["id"]))
    await _call(client, first_key, "send_update", feature="Handover", headline="Only here")

    assert "Only here" in _text(await _call(client, first_key, "search_updates"))
    for arguments in ({}, {"query": "only"}, {"feature": "Handover"}):
        found = await _call(client, second_key, "search_updates", **arguments)
        assert _text(found) == "No updates found."
    assert _text(await _call(client, second_key, "list_features")) == "No features yet."


async def test_a_removed_key_stops_at_once(client: AsyncClient) -> None:
    _, headers, org_id = await _make_person(client)
    connection_id, key = await _make_key(client, headers, org_id)
    assert (await _call(client, key, "list_features")).status_code == 200
    path = f"/organizations/{org_id}/connections/{connection_id}"
    assert (await client.delete(path, headers=headers)).status_code == 204
    assert (await _call(client, key, "list_features")).status_code == 401
    assert (await client.delete(path, headers=headers)).status_code == 404


async def test_a_key_ends_when_its_owner_leaves(client: AsyncClient) -> None:
    _, owner, org_id = await _make_person(client)
    member_id, member, _ = await _make_person(client)
    async with transaction() as session:
        await orgs_repo.add_membership(session, org_id, member_id, role=Role.MEMBER)
    _, key = await _make_key(client, member, org_id)
    assert (await _call(client, key, "list_features")).status_code == 200
    removed = await client.delete(f"/organizations/{org_id}/members/{member_id}", headers=owner)
    assert removed.status_code == 204
    assert (await _call(client, key, "list_features")).status_code == 401


async def test_nobody_sees_or_changes_the_keys_of_a_teammate(client: AsyncClient) -> None:
    _, owner, org_id = await _make_person(client)
    member_id, member, _ = await _make_person(client)
    async with transaction() as session:
        await orgs_repo.add_membership(session, org_id, member_id, role=Role.MEMBER)
    connection_id, _ = await _make_key(client, member, org_id)
    listed = await client.get(f"/organizations/{org_id}/connections", headers=owner)
    assert listed.json()["data"]["connections"] == []
    path = f"/organizations/{org_id}/connections/{connection_id}"
    assert (await client.patch(path, headers=owner, json={"name": "Mine"})).status_code == 404
    assert (await client.delete(path, headers=owner)).status_code == 404


async def test_people_shows_the_names_of_connected_agents(client: AsyncClient) -> None:
    owner_id, owner, org_id = await _make_person(client)
    member_id, member, other_org_id = await _make_person(client)
    async with transaction() as session:
        await orgs_repo.add_membership(session, org_id, member_id, role=Role.MEMBER)

    async def shown() -> dict[UUID, list[str]]:
        listed = await client.get(f"/organizations/{org_id}/members", headers=owner)
        return {UUID(row["user_id"]): row["agents"] for row in listed.json()["data"]["members"]}

    await _make_key(client, member, other_org_id)
    assert await shown() == {owner_id: [], member_id: []}

    first, _ = await _make_key(client, member, org_id)
    second, _ = await _make_key(client, member, org_id)
    assert await shown() == {owner_id: [], member_id: ["Laptop"]}

    path = f"/organizations/{org_id}/connections"
    await client.patch(f"{path}/{second}", headers=member, json={"name": "Codex"})
    assert await shown() == {owner_id: [], member_id: ["Laptop", "Codex"]}

    changed = await client.patch(
        f"/organizations/{org_id}/members/{member_id}", headers=member, json={"job_title": "Lead"}
    )
    assert changed.json()["data"]["agents"] == ["Laptop", "Codex"]

    await client.delete(f"{path}/{first}", headers=member)
    assert await shown() == {owner_id: [], member_id: ["Codex"]}


async def test_last_used_changes_at_most_once_a_minute(client: AsyncClient) -> None:
    _, headers, org_id = await _make_person(client)
    connection_id, key = await _make_key(client, headers, org_id)

    async def use(minutes_ago: int = 0) -> datetime:
        async with transaction() as session:
            if minutes_ago:
                await session.execute(
                    update(Connection)
                    .where(Connection.id == UUID(connection_id))
                    .values(last_used_at=func.now() - timedelta(minutes=minutes_ago))
                )
        assert (await _call(client, key, "list_features")).status_code == 200
        async with transaction() as session:
            used_at = await session.scalar(
                select(Connection.last_used_at).where(Connection.id == UUID(connection_id))
            )
        assert used_at is not None
        return used_at

    first = await use()
    assert await use() == first
    assert await use(minutes_ago=2) > first
