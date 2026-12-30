import asyncio
import json
import time
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from httpx import AsyncClient
from redis.asyncio import Redis
from sqlalchemy import func, select, update

from app.auth import service as auth
from app.config import get_settings
from app.database import transaction
from app.events import service as events
from app.features.models import Feature
from app.oauth.models import Connection
from app.organizations import repository as orgs_repo
from app.organizations.models import Role
from app.updates import service as updates
from app.updates.models import Update
from app.users import service as users


async def _make_user_org_connection(
    client: AsyncClient,
    *,
    name: str | None = None,
) -> tuple[UUID, UUID, Connection, str]:
    email = f"upd-{uuid4().hex[:8]}@example.com"
    async with transaction() as session:
        user = await users.create_if_missing(session, email, name=name)
        url = await auth.create_link_for_user(session, email)
        user_id = user.id
    resp = await client.post("/auth/sessions", json={"token": url.split("#token=", 1)[1]})
    assert resp.status_code == 201
    token = str(resp.json()["data"]["token"])
    org_resp = await client.post(
        "/organizations",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": f"UpdOrg-{uuid4().hex[:6]}"},
    )
    assert org_resp.status_code == 201
    org_id = UUID(org_resp.json()["data"]["id"])
    conn = await _add_connection(org_id, user_id, "Claude Code")
    return user_id, org_id, conn, token


async def _add_connection(org_id: UUID, user_id: UUID, name: str) -> Connection:
    async with transaction() as session:
        conn = Connection(
            id=uuid4(),
            organization_id=org_id,
            user_id=user_id,
            name=name,
        )
        session.add(conn)
        await session.flush()
        return conn


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def _wait_message(pubsub: object, wait_seconds: float = 1.0) -> dict[str, object] | None:
    deadline = time.monotonic() + wait_seconds
    while time.monotonic() < deadline:
        remaining = max(0.05, deadline - time.monotonic())
        message = await pubsub.get_message(  # pyright: ignore[reportAttributeAccessIssue]
            ignore_subscribe_messages=True,
            timeout=remaining,
        )
        if message is not None:
            return message
    return None


async def test_duplicate_update_twice_and_ten_at_once_create_one_row(client: AsyncClient) -> None:
    user_id, org_id, conn, token = await _make_user_org_connection(client)

    async def send_once() -> UUID:
        async with transaction() as session:
            row = await updates.send(
                session,
                conn,
                "Call handover",
                "Handover checks who is free first.",
                "Stops promising unavailable people.",
            )
            return row.id

    first = await send_once()
    second = await send_once()
    assert second == first

    concurrent = await asyncio.gather(*(send_once() for _ in range(10)))
    assert set(concurrent) == {first}

    async with transaction() as session:
        total = (
            await session.execute(
                select(func.count())
                .select_from(Update)
                .where(Update.organization_id == org_id, Update.user_id == user_id)
            )
        ).scalar_one()
        assert total == 1
        await session.execute(
            update(Update)
            .where(Update.id == first)
            .values(created_at=func.now() - timedelta(hours=25))
        )

    after_24h = await send_once()
    assert after_24h != first

    listed = await client.get(f"/organizations/{org_id}/updates", headers=_headers(token))
    assert listed.status_code == 200
    assert len(listed.json()["data"]["updates"]) == 2


async def test_concurrent_new_feature_keeps_first_spelling_and_one_row(client: AsyncClient) -> None:
    _, org_id, conn, token = await _make_user_org_connection(client)

    async def send_with_name(feature_name: str, idx: int) -> UUID:
        async with transaction() as session:
            row = await updates.send(
                session,
                conn,
                feature_name,
                f"Update headline {idx}",
            )
            return row.feature_id

    ids = await asyncio.gather(
        *(
            send_with_name("Call handover" if i % 2 == 0 else "  call   Handover ", i)
            for i in range(8)
        )
    )
    assert len(set(ids)) == 1

    async with transaction() as session:
        features_rows = (
            (await session.execute(select(Feature).where(Feature.organization_id == org_id)))
            .scalars()
            .all()
        )
    assert len(features_rows) == 1
    assert features_rows[0].name in {"Call handover", "call Handover"}

    first_name = features_rows[0].name
    other_case = "CALL HANDOVER" if first_name != "CALL HANDOVER" else "call handover"
    await send_with_name(other_case, 99)

    listed = await client.get(f"/organizations/{org_id}/features", headers=_headers(token))
    assert listed.status_code == 200
    assert len(listed.json()["data"]["features"]) == 1
    assert listed.json()["data"]["features"][0]["name"] == first_name


async def test_search_matches_headline_detail_and_feature_and_handles_bad_syntax(
    client: AsyncClient,
) -> None:
    _, org_id, conn, token = await _make_user_org_connection(client)

    async with transaction() as session:
        await updates.send(
            session,
            conn,
            "Routing",
            "Call handover checks availability.",
            "Queue retries are capped.",
        )
        await updates.send(
            session,
            conn,
            "Handover rules",
            "Updated default wait timer.",
            "Applies to every team.",
        )
        await updates.send(
            session,
            conn,
            "Billing",
            "Invoice footer shows tax ID.",
            "Only PDF exports changed.",
        )

    hit = await client.get(
        f"/organizations/{org_id}/updates",
        headers=_headers(token),
        params={"query": "handover"},
    )
    assert hit.status_code == 200
    headlines = {item["headline"] for item in hit.json()["data"]["updates"]}
    assert headlines == {
        "Call handover checks availability.",
        "Updated default wait timer.",
    }

    detail_hit = await client.get(
        f"/organizations/{org_id}/updates",
        headers=_headers(token),
        params={"query": "PDF"},
    )
    assert detail_hit.status_code == 200
    assert len(detail_hit.json()["data"]["updates"]) == 1
    assert detail_hit.json()["data"]["updates"][0]["feature"]["name"] == "Billing"

    broken = await client.get(
        f"/organizations/{org_id}/updates",
        headers=_headers(token),
        params={"query": "call ("},
    )
    assert broken.status_code == 200


async def test_filters_and_sixty_updates_page_cleanly(client: AsyncClient) -> None:
    user1_id, org_id, conn1, token1 = await _make_user_org_connection(client, name="Riya")
    email2 = f"upd2-{uuid4().hex[:8]}@example.com"
    async with transaction() as session:
        user2 = await users.create_if_missing(session, email2, name="Kabir")
        user2_id = user2.id
        await orgs_repo.add_membership(session, org_id, user2_id, role=Role.MEMBER)
    conn2 = await _add_connection(org_id, user2_id, "Cursor")

    today = datetime.now(UTC).date()
    older = today - timedelta(days=3)

    async with transaction() as session:
        first_feature = None
        for i in range(60):
            conn = conn1 if i % 2 == 0 else conn2
            feat_name = "Alpha" if i % 3 == 0 else "Beta"
            row = await updates.send(session, conn, feat_name, f"Finished item {i:02d}")
            if first_feature is None and feat_name == "Alpha":
                first_feature = row.feature_id
            if i < 10:
                await session.execute(
                    update(Update)
                    .where(Update.id == row.id)
                    .values(created_at=func.now() - timedelta(days=3))
                )
        assert first_feature is not None

    bad_cursor = await client.get(
        f"/organizations/{org_id}/updates",
        headers=_headers(token1),
        params={"offset_id": str(uuid4())},
    )
    assert bad_cursor.status_code == 404
    assert bad_cursor.json()["error"]["code"] == "CURSOR_NOT_FOUND"

    collected: list[str] = []
    offset_id: str | None = None
    pages = 0
    while True:
        params: dict[str, str | int] = {"limit": 25}
        if offset_id is not None:
            params["offset_id"] = offset_id
        resp = await client.get(
            f"/organizations/{org_id}/updates",
            headers=_headers(token1),
            params=params,
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        collected.extend(item["id"] for item in data["updates"])
        pages += 1
        if not data["has_more"]:
            assert data["next_offset_id"] is None
            break
        offset_id = str(data["next_offset_id"])

    assert pages == 3
    assert len(collected) == 60
    assert len(set(collected)) == 60

    combined = await client.get(
        f"/organizations/{org_id}/updates",
        headers=_headers(token1),
        params={
            "feature_id": str(first_feature),
            "user_id": str(user1_id),
            "from": older.isoformat(),
            "to": older.isoformat(),
        },
    )
    assert combined.status_code == 200
    for item in combined.json()["data"]["updates"]:
        assert item["feature"]["id"] == str(first_feature)
        assert item["person"]["id"] == str(user1_id)

    by_user2 = await client.get(
        f"/organizations/{org_id}/updates",
        headers=_headers(token1),
        params={"user_id": str(user2_id), "limit": 100},
    )
    assert by_user2.status_code == 200
    assert len(by_user2.json()["data"]["updates"]) == 30


async def test_delete_permissions_signals_and_removed_member_keeps_updates(
    client: AsyncClient,
) -> None:
    _, org_id, _owner_conn, owner_token = await _make_user_org_connection(client, name="Riya")
    email2 = f"leave-{uuid4().hex[:8]}@example.com"
    async with transaction() as session:
        user2 = await users.create_if_missing(session, email2, name="Kabir")
        user2_id = user2.id
        await orgs_repo.add_membership(session, org_id, user2_id, role=Role.MEMBER)
        link2 = await auth.create_link_for_user(session, email2)
    session2 = await client.post("/auth/sessions", json={"token": link2.split("#token=", 1)[1]})
    member_token = str(session2.json()["data"]["token"])
    conn2 = await _add_connection(org_id, user2_id, "Codex")

    sub_client = Redis.from_url(get_settings().redis_url, decode_responses=True)
    pubsub = sub_client.pubsub()
    await pubsub.subscribe(events.organization_channel(org_id))
    try:
        async with transaction() as session:
            row = await updates.send(session, conn2, "Search", "Added full-text search.")
            update_id = row.id

        sent_signal = await _wait_message(pubsub, wait_seconds=1.0)
        assert sent_signal is not None
        assert json.loads(str(sent_signal["data"])) == {"kind": "update", "id": str(update_id)}

        refused = await client.delete(
            f"/organizations/{org_id}/updates/{update_id}",
            headers=_headers(owner_token),
        )
        assert refused.status_code == 403
        assert refused.json()["error"]["code"] == "FORBIDDEN"

        removed = await client.delete(
            f"/organizations/{org_id}/members/{user2_id}",
            headers=_headers(owner_token),
        )
        assert removed.status_code == 204

        async with transaction() as session:
            conn_left = (
                await session.execute(
                    select(func.count()).select_from(Connection).where(Connection.id == conn2.id)
                )
            ).scalar_one()
        assert conn_left == 0

        fetched = await client.get(
            f"/organizations/{org_id}/updates/{update_id}",
            headers=_headers(owner_token),
        )
        assert fetched.status_code == 200
        assert fetched.json()["data"]["person"]["name"] == "Kabir"

        email3 = f"rejoin-{uuid4().hex[:8]}@example.com"
        async with transaction() as session:
            user3 = await users.create_if_missing(session, email3, name="Maya")
            await orgs_repo.add_membership(session, org_id, user3.id, role=Role.MEMBER)
            await orgs_repo.add_membership(session, org_id, user2_id, role=Role.MEMBER)
            link2_again = await auth.create_link_for_user(session, email2)
        session2_again = await client.post(
            "/auth/sessions",
            json={"token": link2_again.split("#token=", 1)[1]},
        )
        member_token = str(session2_again.json()["data"]["token"])

        deleted = await client.delete(
            f"/organizations/{org_id}/updates/{update_id}",
            headers=_headers(member_token),
        )
        assert deleted.status_code == 204

        gone = await client.get(
            f"/organizations/{org_id}/updates/{update_id}",
            headers=_headers(owner_token),
        )
        assert gone.status_code == 404
        assert gone.json()["error"]["code"] == "UPDATE_NOT_FOUND"
    finally:
        await pubsub.aclose()
        await sub_client.aclose()
