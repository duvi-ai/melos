import asyncio
import json
import time
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient
from redis.asyncio import Redis
from redis.exceptions import RedisError
from sqlalchemy import text

from app.auth import service as auth
from app.config import get_settings
from app.database import transaction
from app.events import service as events
from app.organizations import repository as orgs_repo
from app.organizations.models import Role
from app.users import service as users


async def _make_user_and_token(client: AsyncClient) -> tuple[UUID, str, str]:
    email = f"ev-{uuid4().hex[:8]}@example.com"
    async with transaction() as session:
        user = await users.create_if_missing(session, email)
        url = await auth.create_link_for_user(session, email)
        user_id = user.id
    resp = await client.post("/auth/sessions", json={"token": url.split("#token=", 1)[1]})
    assert resp.status_code == 201
    return user_id, email, str(resp.json()["data"]["token"])


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def test_events_stream_requires_auth_and_membership(client: AsyncClient) -> None:
    _, _, owner_token = await _make_user_and_token(client)
    _, _, outsider_token = await _make_user_and_token(client)

    org_resp = await client.post(
        "/organizations",
        headers=_headers(owner_token),
        json={"name": f"EvOrg-{uuid4().hex[:6]}"},
    )
    assert org_resp.status_code == 201
    org_id = str(org_resp.json()["data"]["id"])

    unauth = await client.get(f"/organizations/{org_id}/events")
    assert unauth.status_code == 401

    outsider = await client.get(
        f"/organizations/{org_id}/events",
        headers=_headers(outsider_token),
    )
    assert outsider.status_code == 404
    assert outsider.json()["error"]["code"] == "ORGANIZATION_NOT_FOUND"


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


async def test_signal_sent_after_commit_and_dropped_on_rollback(client: AsyncClient) -> None:
    _, _, owner_token = await _make_user_and_token(client)
    org_resp = await client.post(
        "/organizations",
        headers=_headers(owner_token),
        json={"name": f"EvCommit-{uuid4().hex[:6]}"},
    )
    org_id = UUID(org_resp.json()["data"]["id"])
    channel = events.organization_channel(org_id)

    sub_client = Redis.from_url(get_settings().redis_url, decode_responses=True)
    pubsub = sub_client.pubsub()
    await pubsub.subscribe(channel)
    try:
        try:
            async with transaction() as session:
                events.tell_organization(session, org_id, "member", uuid4())
                raise RuntimeError("force rollback")
        except RuntimeError:
            pass

        dropped = await _wait_message(pubsub, wait_seconds=0.3)
        assert dropped is None

        target_id = uuid4()
        async with transaction() as session:
            events.tell_organization(session, org_id, "member", target_id)
            early = await _wait_message(pubsub, wait_seconds=0.2)
            assert early is None

        received = await _wait_message(pubsub, wait_seconds=1.0)
        assert received is not None
        payload = json.loads(str(received["data"]))
        assert payload == {"kind": "member", "id": str(target_id)}
    finally:
        await pubsub.aclose()
        await sub_client.aclose()


async def test_member_role_change_emits_member_signal(client: AsyncClient) -> None:
    _, _, owner_token = await _make_user_and_token(client)
    member_id, _, _ = await _make_user_and_token(client)

    org_resp = await client.post(
        "/organizations",
        headers=_headers(owner_token),
        json={"name": f"EvRole-{uuid4().hex[:6]}"},
    )
    org_id = UUID(org_resp.json()["data"]["id"])

    async with transaction() as session:
        await orgs_repo.add_membership(session, org_id, member_id, role=Role.MEMBER)

    sub_client = Redis.from_url(get_settings().redis_url, decode_responses=True)
    pubsub = sub_client.pubsub()
    await pubsub.subscribe(events.organization_channel(org_id))
    try:
        patch = await client.patch(
            f"/organizations/{org_id}/members/{member_id}",
            headers=_headers(owner_token),
            json={"role": "lead"},
        )
        assert patch.status_code == 200

        received = await _wait_message(pubsub, wait_seconds=1.0)
        assert received is not None
        payload = json.loads(str(received["data"]))
        assert payload == {"kind": "member", "id": str(member_id)}
    finally:
        await pubsub.aclose()
        await sub_client.aclose()


async def test_save_succeeds_when_redis_publish_fails(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _, _, owner_token = await _make_user_and_token(client)
    member_id, _, _ = await _make_user_and_token(client)

    org_resp = await client.post(
        "/organizations",
        headers=_headers(owner_token),
        json={"name": f"EvDown-{uuid4().hex[:6]}"},
    )
    org_id = UUID(org_resp.json()["data"]["id"])
    async with transaction() as session:
        await orgs_repo.add_membership(session, org_id, member_id, role=Role.MEMBER)

    class BrokenRedis:
        async def publish(self, channel: str, message: str) -> None:
            raise RedisError(f"down for {channel}: {message}")

    monkeypatch.setattr(events, "get_redis", lambda: BrokenRedis())

    patch = await client.patch(
        f"/organizations/{org_id}/members/{member_id}",
        headers=_headers(owner_token),
        json={"role": "lead"},
    )
    assert patch.status_code == 200
    assert patch.json()["data"]["role"] == "lead"


async def test_events_stream_does_not_hold_db_connection(client: AsyncClient) -> None:
    from app.events.router import _verify_access

    _, _, owner_token = await _make_user_and_token(client)
    org_resp = await client.post(
        "/organizations",
        headers=_headers(owner_token),
        json={"name": f"EvPool-{uuid4().hex[:6]}"},
    )
    org_id = UUID(org_resp.json()["data"]["id"])

    await _verify_access(org_id, owner_token)
    async with transaction() as session:
        active = (
            await session.execute(
                text(
                    "SELECT count(*) FROM pg_stat_activity "
                    "WHERE datname = current_database() AND state = 'active'"
                )
            )
        ).scalar_one()
    assert active <= 2
    await asyncio.sleep(0)


async def test_stream_closes_after_access_removed_even_during_redis_outage(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.events import router as events_router

    monkeypatch.setattr(events_router, "RECHECK_INTERVAL_SECONDS", 0.15)
    monkeypatch.setattr(events_router, "POLL_TIMEOUT_SECONDS", 0.1)

    _, _, owner_token = await _make_user_and_token(client)
    member_id, _, member_token = await _make_user_and_token(client)
    org_resp = await client.post(
        "/organizations",
        headers=_headers(owner_token),
        json={"name": f"EvRevoke-{uuid4().hex[:6]}"},
    )
    org_id = UUID(org_resp.json()["data"]["id"])
    async with transaction() as session:
        await orgs_repo.add_membership(session, org_id, member_id, role=Role.MEMBER)

    class FakeRequest:
        async def is_disconnected(self) -> bool:
            return False

    class DownPubSub:
        async def subscribe(self, *channels: str) -> None:
            raise RedisError(f"down: {channels}")

        async def aclose(self) -> None:
            return None

    class DownClient:
        def pubsub(self) -> DownPubSub:
            return DownPubSub()

        async def aclose(self) -> None:
            return None

    monkeypatch.setattr(events, "new_subscriber_client", lambda: DownClient())

    async def consume() -> None:
        stream = events_router.stream_events(
            org_id,
            member_id,
            member_token,
            FakeRequest(),  # pyright: ignore[reportArgumentType]
        )
        async for _ in stream:
            pass

    task = asyncio.create_task(consume())
    await asyncio.sleep(0.1)
    removed = await client.delete(
        f"/organizations/{org_id}/members/{member_id}",
        headers=_headers(owner_token),
    )
    assert removed.status_code == 204
    await asyncio.wait_for(task, timeout=2.0)


async def test_stream_closes_after_access_removed_when_redis_is_up(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.events import router as events_router

    monkeypatch.setattr(events_router, "RECHECK_INTERVAL_SECONDS", 0.15)
    monkeypatch.setattr(events_router, "POLL_TIMEOUT_SECONDS", 0.1)

    _, _, owner_token = await _make_user_and_token(client)
    member_id, _, member_token = await _make_user_and_token(client)
    org_resp = await client.post(
        "/organizations",
        headers=_headers(owner_token),
        json={"name": f"EvRevokeUp-{uuid4().hex[:6]}"},
    )
    org_id = UUID(org_resp.json()["data"]["id"])
    async with transaction() as session:
        await orgs_repo.add_membership(session, org_id, member_id, role=Role.MEMBER)

    class FakeRequest:
        async def is_disconnected(self) -> bool:
            return False

    async def consume() -> None:
        stream = events_router.stream_events(
            org_id,
            member_id,
            member_token,
            FakeRequest(),  # pyright: ignore[reportArgumentType]
        )
        async for _ in stream:
            pass

    task = asyncio.create_task(consume())
    await asyncio.sleep(0.1)
    removed = await client.delete(
        f"/organizations/{org_id}/members/{member_id}",
        headers=_headers(owner_token),
    )
    assert removed.status_code == 204
    await asyncio.wait_for(task, timeout=2.0)
