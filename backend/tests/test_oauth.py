import base64
import hashlib
import json
import secrets
from collections.abc import AsyncGenerator
from datetime import timedelta
from urllib.parse import parse_qs, urlparse
from uuid import UUID, uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, update

from app.auth import service as auth
from app.clients import web
from app.database import transaction
from app.main import app
from app.oauth import service_oauth as oauth_flow
from app.oauth.models import OAuthClient
from app.organizations import service as orgs
from app.users import service as users

BASE = "http://localhost:3000"
RESOURCE = f"{BASE}/mcp"
MCP_HEADERS = {
    "Accept": "application/json, text/event-stream",
    "Content-Type": "application/json",
}


@pytest.fixture
async def oauth_client() -> AsyncGenerator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url=BASE) as connected:
        yield connected


def _pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(32)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")
    return verifier, challenge


async def _make_user_org_session(
    oauth_client: AsyncClient,
) -> tuple[UUID, UUID, dict[str, str]]:
    email = f"oauth-{uuid4().hex[:8]}@example.com"
    async with transaction() as session:
        user = await users.create_if_missing(session, email, name="OAuth Person")
        org, _ = await orgs.create_organization(session, user, name=f"Org-{uuid4().hex[:6]}")
        url = await auth.create_link_for_user(session, email)
        user_id, org_id = user.id, org.id
    resp = await oauth_client.post("/auth/sessions", json={"token": url.split("#token=", 1)[1]})
    assert resp.status_code == 201
    token = str(resp.json()["data"]["token"])
    return user_id, org_id, {"Authorization": f"Bearer {token}"}


def _install_fake_client(
    monkeypatch: pytest.MonkeyPatch,
    client_id: str,
    *,
    name: str = "Claude Code",
    redirect_uris: list[str] | None = None,
    extra: dict[str, object] | None = None,
) -> list[str]:
    calls: list[str] = []
    doc: dict[str, object] = {
        "client_id": client_id,
        "client_name": name,
        "redirect_uris": redirect_uris or ["http://localhost/callback"],
    }
    if extra:
        doc.update(extra)

    async def fake_fetch(url: str, **_kwargs: object) -> web.FetchedPage:
        calls.append(url)
        return web.FetchedPage(
            url=url,
            status_code=200,
            content_type="application/json",
            body=json.dumps(doc).encode("utf-8"),
        )

    monkeypatch.setattr(web, "fetch_https", fake_fetch)
    return calls


async def _start_and_allow(
    oauth_client: AsyncClient,
    headers: dict[str, str],
    org_id: UUID,
    client_id: str,
    redirect_uri: str,
    challenge: str,
    *,
    state: str = "xyz123",
    resource: str = RESOURCE,
) -> tuple[str, str]:
    auth_resp = await oauth_client.get(
        "/oauth/authorize",
        params={
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "state": state,
            "resource": resource,
        },
        follow_redirects=False,
    )
    assert auth_resp.status_code == 302, auth_resp.text
    location = auth_resp.headers["location"]
    assert location.startswith(f"{BASE}/connect/")
    request_id = location.rsplit("/", 1)[1]

    info = await oauth_client.get(f"/connect/{request_id}", headers=headers)
    assert info.status_code == 200, info.text
    assert info.json()["data"]["client_host"] == urlparse(client_id).hostname

    allowed = await oauth_client.post(
        f"/connect/{request_id}",
        headers=headers,
        json={"action": "allow", "organization_id": str(org_id)},
    )
    assert allowed.status_code == 200, allowed.text
    redirect_to = allowed.json()["data"]["redirect_to"]
    qs = parse_qs(urlparse(redirect_to).query)
    assert qs["state"] == [state]
    return request_id, qs["code"][0]


async def test_metadata_issuer_matches_and_has_cimd_and_revoke(oauth_client: AsyncClient) -> None:
    prm = await oauth_client.get("/.well-known/oauth-protected-resource/mcp")
    assert prm.status_code == 200
    prm_data = prm.json()

    asm = await oauth_client.get("/.well-known/oauth-authorization-server")
    assert asm.status_code == 200
    asm_data = asm.json()

    assert asm_data["issuer"] == BASE
    assert prm_data["authorization_servers"] == [asm_data["issuer"]]
    assert asm_data["client_id_metadata_document_supported"] is True
    assert asm_data["token_endpoint_auth_methods_supported"] == ["none"]
    assert asm_data["code_challenge_methods_supported"] == ["S256"]
    assert asm_data["authorization_endpoint"] == f"{BASE}/oauth/authorize"
    assert asm_data["token_endpoint"] == f"{BASE}/oauth/token"
    assert asm_data["revocation_endpoint"] == f"{BASE}/oauth/revoke"


async def test_cimd_validation_and_caching(
    oauth_client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert await oauth_flow.get_or_fetch_client("https://no-path.example.com") is None
    assert await oauth_flow.get_or_fetch_client("https://no-path.example.com/") is None

    mismatch_id = f"https://mismatch-{uuid4().hex[:6]}.example.com/client.json"

    async def mismatch_fetch(url: str, **_kwargs: object) -> web.FetchedPage:
        return web.FetchedPage(
            url=url,
            status_code=200,
            content_type="application/json",
            body=json.dumps(
                {
                    "client_id": "https://other.example.com/client.json",
                    "redirect_uris": ["http://localhost/callback"],
                }
            ).encode("utf-8"),
        )

    monkeypatch.setattr(web, "fetch_https", mismatch_fetch)
    assert await oauth_flow.get_or_fetch_client(mismatch_id) is None

    secret_id = f"https://secret-{uuid4().hex[:6]}.example.com/client.json"
    _install_fake_client(monkeypatch, secret_id, extra={"client_secret": "nope"})
    assert await oauth_flow.get_or_fetch_client(secret_id) is None

    good_id = f"https://good-{uuid4().hex[:6]}.example.com/oauth/client.json"
    calls = _install_fake_client(monkeypatch, good_id, name="Good Agent")
    first = await oauth_flow.get_or_fetch_client(good_id)
    second = await oauth_flow.get_or_fetch_client(good_id)
    assert first is not None
    assert second == first
    assert len(calls) == 1

    async with transaction() as session:
        await session.execute(
            update(OAuthClient)
            .where(OAuthClient.client_id == good_id)
            .values(fetched_at=func.now() - timedelta(hours=25))
        )
    third = await oauth_flow.get_or_fetch_client(good_id)
    assert third is not None
    assert len(calls) == 2


async def test_full_pkce_flow_loopback_port_and_refusals(
    oauth_client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _, org_id, headers = await _make_user_org_session(oauth_client)
    _, other_org_id, _ = await _make_user_org_session(oauth_client)
    client_id = f"https://agent-{uuid4().hex[:6]}.example.com/oauth/metadata"
    _install_fake_client(
        monkeypatch,
        client_id,
        name="Claude Code",
        redirect_uris=["http://localhost/callback", "http://127.0.0.1/callback", "http://[::1]/cb"],
    )
    verifier, challenge = _pkce_pair()

    plain_resp = await oauth_client.get(
        "/oauth/authorize",
        params={
            "client_id": client_id,
            "redirect_uri": "http://localhost:53211/callback",
            "response_type": "code",
            "code_challenge": verifier,
            "code_challenge_method": "plain",
            "resource": RESOURCE,
        },
        follow_redirects=False,
    )
    assert plain_resp.status_code == 302
    assert "error=invalid_request" in plain_resp.headers["location"]

    bad_redirect = await oauth_client.get(
        "/oauth/authorize",
        params={
            "client_id": client_id,
            "redirect_uri": "http://localhost:53211/evil",
            "response_type": "code",
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "resource": RESOURCE,
        },
        follow_redirects=False,
    )
    assert bad_redirect.status_code == 400
    assert bad_redirect.json()["error"] == "invalid_request"

    missing_res = await oauth_client.get(
        "/oauth/authorize",
        params={
            "client_id": client_id,
            "redirect_uri": "http://localhost:53211/callback",
            "response_type": "code",
            "code_challenge": challenge,
            "code_challenge_method": "S256",
        },
        follow_redirects=False,
    )
    assert missing_res.status_code == 302
    assert "error=invalid_target" in missing_res.headers["location"]

    req_id, code = await _start_and_allow(
        oauth_client, headers, org_id, client_id, "http://localhost:53211/callback", challenge
    )
    reused_req = await oauth_client.post(
        f"/connect/{req_id}",
        headers=headers,
        json={"action": "allow", "organization_id": str(org_id)},
    )
    assert reused_req.status_code == 410

    wrong_org = await oauth_client.get(
        "/oauth/authorize",
        params={
            "client_id": client_id,
            "redirect_uri": "http://127.0.0.1:41234/callback",
            "response_type": "code",
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "resource": RESOURCE,
        },
        follow_redirects=False,
    )
    wrong_req_id = wrong_org.headers["location"].rsplit("/", 1)[1]
    denied_org = await oauth_client.post(
        f"/connect/{wrong_req_id}",
        headers=headers,
        json={"action": "allow", "organization_id": str(other_org_id)},
    )
    assert denied_org.status_code == 404
    cancelled = await oauth_client.post(
        f"/connect/{wrong_req_id}",
        headers=headers,
        json={"action": "cancel"},
    )
    assert cancelled.status_code == 200
    assert "error=access_denied" in cancelled.json()["data"]["redirect_to"]

    bad_verifier = await oauth_client.post(
        "/oauth/token",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": "http://localhost:53211/callback",
            "client_id": client_id,
            "code_verifier": "wrong-verifier",
        },
    )
    assert bad_verifier.status_code == 400
    assert bad_verifier.json()["error"] == "invalid_grant"

    tokens_resp = await oauth_client.post(
        "/oauth/token",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": "http://localhost:53211/callback",
            "client_id": client_id,
            "code_verifier": verifier,
        },
    )
    assert tokens_resp.status_code == 200, tokens_resp.text
    tokens = tokens_resp.json()
    access_token = tokens["access_token"]
    refresh_token = tokens["refresh_token"]
    assert tokens["scope"] == "updates"
    assert tokens["expires_in"] == 3600

    mcp_ok = await oauth_client.post(
        "/mcp",
        headers={**MCP_HEADERS, "Authorization": f"Bearer {access_token}"},
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
    )
    assert mcp_ok.status_code == 200

    rotated_resp = await oauth_client.post(
        "/oauth/token",
        data={
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
            "client_id": client_id,
        },
    )
    assert rotated_resp.status_code == 200, rotated_resp.text
    new_access = rotated_resp.json()["access_token"]
    new_refresh = rotated_resp.json()["refresh_token"]
    assert new_access != access_token
    assert new_refresh != refresh_token

    old_access_refused = await oauth_client.post(
        "/mcp",
        headers={**MCP_HEADERS, "Authorization": f"Bearer {access_token}"},
        json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
    )
    assert old_access_refused.status_code == 401

    replay_refresh = await oauth_client.post(
        "/oauth/token",
        data={
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
            "client_id": client_id,
        },
    )
    assert replay_refresh.status_code == 400
    assert replay_refresh.json()["error"] == "invalid_grant"

    after_replay = await oauth_client.post(
        "/mcp",
        headers={**MCP_HEADERS, "Authorization": f"Bearer {new_access}"},
        json={"jsonrpc": "2.0", "id": 3, "method": "tools/list"},
    )
    assert after_replay.status_code == 401
