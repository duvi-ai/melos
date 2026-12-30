import asyncio
from datetime import timedelta
from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select, update

from app.auth import service as auth
from app.database import transaction
from app.oauth import service_oauth as oauth_flow
from app.oauth.models import Connection, OAuthCode, OAuthRequest, OAuthTokenRow
from tests.test_oauth import (
    MCP_HEADERS,
    _install_fake_client,
    _make_user_org_session,
    _pkce_pair,
    _start_and_allow,
    oauth_client,
)

__all__ = ["oauth_client"]


async def test_expired_code_used_code_replay_wrong_resource_revoke_and_clean(
    oauth_client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _, org_id, headers = await _make_user_org_session(oauth_client)
    client_id = f"https://replay-{uuid4().hex[:6]}.example.com/client.json"
    _install_fake_client(monkeypatch, client_id, redirect_uris=["http://[::1]/callback"])

    v1, c1 = _pkce_pair()
    _, exp_code = await _start_and_allow(
        oauth_client, headers, org_id, client_id, "http://[::1]:45000/callback", c1
    )
    async with transaction() as session:
        await session.execute(
            update(OAuthCode)
            .where(OAuthCode.code_hash == auth.hash_token(exp_code))
            .values(expires_at=func.now() - timedelta(seconds=5))
        )
    exp_resp = await oauth_client.post(
        "/oauth/token",
        data={
            "grant_type": "authorization_code",
            "code": exp_code,
            "redirect_uri": "http://[::1]:45000/callback",
            "client_id": client_id,
            "code_verifier": v1,
        },
    )
    assert exp_resp.status_code == 400

    v2, c2 = _pkce_pair()
    _, race_code = await _start_and_allow(
        oauth_client, headers, org_id, client_id, "http://[::1]:45001/callback", c2
    )
    race = await asyncio.gather(
        oauth_client.post(
            "/oauth/token",
            data={
                "grant_type": "authorization_code",
                "code": race_code,
                "redirect_uri": "http://[::1]:45001/callback",
                "client_id": client_id,
                "code_verifier": v2,
            },
        ),
        oauth_client.post(
            "/oauth/token",
            data={
                "grant_type": "authorization_code",
                "code": race_code,
                "redirect_uri": "http://[::1]:45001/callback",
                "client_id": client_id,
                "code_verifier": v2,
            },
        ),
    )
    assert sorted(r.status_code for r in race) == [200, 400]
    winner_access = next(r.json()["access_token"] for r in race if r.status_code == 200)
    after_race = await oauth_client.post(
        "/mcp",
        headers={**MCP_HEADERS, "Authorization": f"Bearer {winner_access}"},
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
    )
    assert after_race.status_code == 401

    v3, c3 = _pkce_pair()
    _, other_code = await _start_and_allow(
        oauth_client, headers, org_id, client_id, "http://[::1]:45002/callback", c3
    )
    t3 = (
        await oauth_client.post(
            "/oauth/token",
            data={
                "grant_type": "authorization_code",
                "code": other_code,
                "redirect_uri": "http://[::1]:45002/callback",
                "client_id": client_id,
                "code_verifier": v3,
            },
        )
    ).json()
    async with transaction() as session:
        await session.execute(
            update(OAuthTokenRow)
            .where(OAuthTokenRow.access_hash == auth.hash_token(t3["access_token"]))
            .values(resource="https://other-server.example.com/mcp")
        )
    wrong_res = await oauth_client.post(
        "/mcp",
        headers={**MCP_HEADERS, "Authorization": f"Bearer {t3['access_token']}"},
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
    )
    assert wrong_res.status_code in {401, 403}

    v4, c4 = _pkce_pair()
    _, rev_code = await _start_and_allow(
        oauth_client, headers, org_id, client_id, "http://[::1]:45003/callback", c4
    )
    t4 = (
        await oauth_client.post(
            "/oauth/token",
            data={
                "grant_type": "authorization_code",
                "code": rev_code,
                "redirect_uri": "http://[::1]:45003/callback",
                "client_id": client_id,
                "code_verifier": v4,
            },
        )
    ).json()
    revoked = await oauth_client.post(
        "/oauth/revoke",
        data={"token": t4["access_token"], "client_id": client_id},
    )
    assert revoked.status_code == 200
    after_revoke = await oauth_client.post(
        "/mcp",
        headers={**MCP_HEADERS, "Authorization": f"Bearer {t4['access_token']}"},
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
    )
    assert after_revoke.status_code == 401

    async with transaction() as session:
        await session.execute(
            update(OAuthRequest).values(expires_at=func.now() - timedelta(minutes=1))
        )
        await session.execute(
            update(OAuthTokenRow)
            .where(OAuthTokenRow.access_hash == auth.hash_token(t4["access_token"]))
            .values(refresh_expires_at=func.now() - timedelta(days=1))
        )
    async with transaction() as session:
        removed = await oauth_flow.clean_expired(session)
    assert removed >= 2
    async with transaction() as session:
        remaining = (
            await session.execute(select(func.count()).select_from(Connection))
        ).scalar_one()
    assert remaining >= 1
