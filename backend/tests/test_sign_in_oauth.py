import asyncio
import base64
import hashlib
import secrets
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import timedelta
from urllib.parse import parse_qs, urlsplit
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import func, select, update

from app.auth import service as auth
from app.clients import web
from app.database import transaction
from app.oauth import repository_oauth as oauth_repo
from app.oauth import service_oauth as oauth
from app.oauth.models import Connection, OAuthClient, OAuthCode, OAuthTokenRow
from app.users import service as users

SITE = "http://localhost:3000"
BACK = "http://localhost:53211/callback"


@dataclass
class Agent:
    http: AsyncClient
    client_id: str
    person: dict[str, str]
    organization_id: UUID
    verifier: str

    async def authorize(self, **changes: str | None) -> Response:
        digest = hashlib.sha256(self.verifier.encode()).digest()
        params = {
            "client_id": self.client_id,
            "redirect_uri": BACK,
            "response_type": "code",
            "code_challenge": base64.urlsafe_b64encode(digest).decode().rstrip("="),
            "code_challenge_method": "S256",
            "state": "kept",
            "resource": f"{SITE}/mcp",
        } | changes
        given = {name: value for name, value in params.items() if value is not None}
        return await self.http.get("/oauth/authorize", params=given)

    async def answer(self, request_id: str, organization_id: UUID | None) -> Response:
        return await self.http.post(
            f"/connect/{request_id}",
            headers=self.person,
            json={"organization_id": str(organization_id) if organization_id else None},
        )

    async def ask(self) -> str:
        asked = await self.authorize()
        assert asked.headers["location"].startswith(f"{SITE}/connect/")
        return asked.headers["location"].rsplit("/", 1)[1]

    async def get_code(self) -> str:
        answered = await self.answer(await self.ask(), self.organization_id)
        return _query(answered.json()["data"]["redirect_to"])["code"]

    async def swap(self, code: str, **changes: str) -> Response:
        form = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": BACK,
            "client_id": self.client_id,
            "code_verifier": self.verifier,
        }
        return await self.http.post("/oauth/token", data=form | changes)

    async def refresh(self, token: str, **changes: str) -> Response:
        form = {"grant_type": "refresh_token", "refresh_token": token, "client_id": self.client_id}
        return await self.http.post("/oauth/token", data=form | changes)

    async def use(self, token: str) -> int:
        answer = await self.http.post(
            f"{SITE}/mcp",
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/json, text/event-stream",
            },
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
        )
        return answer.status_code


def _query(address: str) -> dict[str, str]:
    return {name: values[0] for name, values in parse_qs(urlsplit(address).query).items()}


async def _keep_client(redirect_uris: list[str]) -> str:
    client_id = f"https://{uuid4().hex[:8]}.invalid/client.json"
    async with transaction() as session:
        await oauth_repo.save_client(
            session, client_id=client_id, name="Test agent", redirect_uris=redirect_uris
        )
    return client_id


@pytest.fixture
async def agent(client: AsyncClient) -> Agent:
    async with transaction() as session:
        user = await users.create_if_missing(session, f"oauth-{uuid4().hex[:8]}@example.com")
        token, _ = await auth.create_session_for_user(session, user.id)
    person = {"Authorization": f"Bearer {token}"}
    made = await client.post("/organizations", headers=person, json={"name": "Agents"})
    return Agent(
        http=client,
        client_id=await _keep_client(["http://localhost/callback", "https://agent.invalid/back"]),
        person=person,
        organization_id=UUID(made.json()["data"]["id"]),
        verifier=secrets.token_urlsafe(48),
    )


async def test_an_agent_signs_in_with_the_browser(agent: Agent) -> None:
    request_id = await agent.ask()
    shown = await agent.http.get(f"/connect/{request_id}", headers=agent.person)
    assert shown.json()["data"]["client_host"] == urlsplit(agent.client_id).hostname
    assert shown.json()["data"]["redirect_host"] == "localhost"

    answered = await agent.answer(request_id, agent.organization_id)
    back = answered.json()["data"]["redirect_to"]
    assert back.startswith(f"{BACK}?")
    assert (_query(back)["state"], _query(back)["iss"]) == ("kept", SITE)
    assert (await agent.answer(request_id, agent.organization_id)).status_code == 410

    tokens = await agent.swap(_query(back)["code"])
    assert tokens.status_code == 200
    assert await agent.use(tokens.json()["access_token"]) == 200
    assert await agent.use(tokens.json()["refresh_token"]) == 401


async def test_both_metadata_pages_name_the_same_issuer(client: AsyncClient) -> None:
    server = (await client.get("/.well-known/oauth-authorization-server")).json()
    resource = (await client.get("/.well-known/oauth-protected-resource/mcp")).json()
    assert resource["authorization_servers"] == [server["issuer"]] == [SITE]
    assert server["client_id_metadata_document_supported"] is True
    assert server["code_challenge_methods_supported"] == ["S256"]
    assert server["token_endpoint"] == f"{SITE}/oauth/token"
    assert server["revocation_endpoint"] == f"{SITE}/oauth/revoke"


@pytest.mark.parametrize(
    "redirect_uri",
    [
        "http://localhost:53211/other",
        "http://127.0.0.1:53211/callback",
        "http://someone@localhost:53211/callback",
        "https://localhost:53211/callback",
        "https://agent.invalid:8443/back",
        "https://agent.invalid/back?more=1",
        "javascript:alert(1)//http://localhost/callback",
    ],
)
async def test_an_unknown_redirect_address_is_never_followed(
    agent: Agent, redirect_uri: str
) -> None:
    asked = await agent.authorize(redirect_uri=redirect_uri)
    assert asked.status_code == 400
    assert "location" not in asked.headers


@pytest.mark.parametrize(
    "changes",
    [
        {"code_challenge_method": "plain"},
        {"code_challenge": "short"},
        {"code_challenge": None},
        {"resource": "https://elsewhere.invalid/mcp"},
        {"resource": None},
        {"scope": "everything"},
        {"state": "a\0b"},
    ],
)
async def test_a_request_that_asks_wrongly_never_reaches_a_person(
    agent: Agent, changes: dict[str, str | None]
) -> None:
    asked = await agent.authorize(**changes)
    assert asked.status_code == 302
    assert asked.headers["location"].startswith(f"{BACK}?")
    assert "error" in _query(asked.headers["location"])


async def test_only_a_member_can_allow_and_cancel_gives_nothing(agent: Agent) -> None:
    request_id = await agent.ask()
    assert (await agent.http.get(f"/connect/{request_id}")).status_code == 401
    assert (await agent.answer(request_id, uuid4())).status_code == 404
    cancelled = await agent.answer(request_id, None)
    query = _query(cancelled.json()["data"]["redirect_to"])
    assert query == {"error": "access_denied", "state": "kept", "iss": SITE}
    assert (await agent.answer(request_id, agent.organization_id)).status_code == 410


async def test_a_code_needs_its_verifier_client_and_address(agent: Agent) -> None:
    code = await agent.get_code()
    other = await _keep_client(["http://localhost/callback"])
    assert (await agent.swap(code, code_verifier="wrong")).status_code == 400
    assert (await agent.swap(code, client_id=other)).status_code == 400
    assert (await agent.swap(code, redirect_uri=f"{BACK}2")).status_code == 400
    assert (await agent.swap(code)).status_code == 200


async def _make_old(code: str) -> None:
    async with transaction() as session:
        await session.execute(
            update(OAuthCode)
            .where(OAuthCode.code_hash == auth.hash_token(code))
            .values(expires_at=func.now() - timedelta(seconds=1))
        )


async def test_an_old_code_is_refused(agent: Agent) -> None:
    code = await agent.get_code()
    await _make_old(code)
    assert (await agent.swap(code)).status_code == 400


async def test_a_code_used_twice_ends_the_connection(agent: Agent) -> None:
    code = await agent.get_code()
    tokens = (await agent.swap(code)).json()
    assert await agent.use(tokens["access_token"]) == 200
    await _make_old(code)
    assert (await agent.swap(code)).status_code == 400
    assert await agent.use(tokens["access_token"]) == 401
    assert (await agent.refresh(tokens["refresh_token"])).status_code == 400


async def test_a_code_or_refresh_token_sent_twice_at_once_works_for_nobody(agent: Agent) -> None:
    code = await agent.get_code()
    swapped = await asyncio.gather(agent.swap(code), agent.swap(code))
    assert sorted(answer.status_code for answer in swapped) == [200, 400]
    for answer in swapped:
        if answer.status_code == 200:
            assert await agent.use(answer.json()["access_token"]) == 401

    token = (await agent.swap(await agent.get_code())).json()["refresh_token"]
    refreshed = await asyncio.gather(agent.refresh(token), agent.refresh(token))
    assert sorted(answer.status_code for answer in refreshed) == [200, 400]
    for answer in refreshed:
        if answer.status_code == 200:
            assert await agent.use(answer.json()["access_token"]) == 401


async def test_two_that_both_loaded_a_code_or_refresh_token_get_one_answer(agent: Agent) -> None:
    async def swap(secret: str, how: Callable[..., Awaitable[oauth.Tokens | None]]) -> bool:
        async with transaction() as session:
            return await how(session, secret, agent.client_id) is not None

    code = await agent.get_code()
    won = await asyncio.gather(*(swap(code, oauth.swap_code) for _ in range(5)))
    assert sum(won) == 1
    token = (await agent.swap(await agent.get_code())).json()["refresh_token"]
    won = await asyncio.gather(*(swap(token, oauth.swap_refresh) for _ in range(5)))
    assert sum(won) == 1


async def test_an_old_refresh_token_ends_the_connection(agent: Agent) -> None:
    first = (await agent.swap(await agent.get_code())).json()
    second = (await agent.refresh(first["refresh_token"])).json()
    assert await agent.use(first["access_token"]) == 401
    assert await agent.use(second["access_token"]) == 200

    other = await _keep_client(["http://localhost/callback"])
    stolen = await agent.refresh(second["refresh_token"], client_id=other)
    assert stolen.status_code == 400
    assert await agent.use(second["access_token"]) == 200

    assert (await agent.refresh(first["refresh_token"])).status_code == 400
    assert await agent.use(second["access_token"]) == 401
    assert (await agent.refresh(second["refresh_token"])).status_code == 400


async def test_a_token_that_is_old_or_for_another_server_is_refused(agent: Agent) -> None:
    for changes in (
        {"expires_at": func.now() - timedelta(seconds=1)},
        {"resource": "https://elsewhere.invalid/mcp"},
    ):
        tokens = (await agent.swap(await agent.get_code())).json()
        async with transaction() as session:
            await session.execute(
                update(OAuthTokenRow)
                .where(OAuthTokenRow.access_hash == auth.hash_token(tokens["access_token"]))
                .values(**changes)
            )
        assert await agent.use(tokens["access_token"]) in {401, 403}


async def test_revoking_and_removing_both_stop_the_agent(agent: Agent) -> None:
    revoked = (await agent.swap(await agent.get_code())).json()["access_token"]
    form = {"token": revoked, "client_id": agent.client_id}
    assert (await agent.http.post("/oauth/revoke", data=form)).status_code == 200
    assert await agent.use(revoked) == 401

    removed = (await agent.swap(await agent.get_code())).json()["access_token"]
    path = f"/organizations/{agent.organization_id}/connections"
    listed = await agent.http.get(path, headers=agent.person)
    (connection,) = listed.json()["data"]["connections"]
    await agent.http.delete(f"{path}/{connection['id']}", headers=agent.person)
    assert await agent.use(removed) == 401


async def test_an_agent_goes_on_while_its_website_is_away(agent: Agent) -> None:
    tokens = (await agent.swap(await agent.get_code())).json()
    async with transaction() as session:
        await session.execute(
            update(OAuthClient)
            .where(OAuthClient.client_id == agent.client_id)
            .values(fetched_at=func.now() - timedelta(days=2))
        )
        await oauth.clean(session)
    assert (await agent.refresh(tokens["refresh_token"])).status_code == 200


async def test_no_code_or_token_is_kept_in_the_open(agent: Agent) -> None:
    code = await agent.get_code()
    tokens = (await agent.swap(code)).json()
    async with transaction() as session:
        connection_id = await session.scalar(
            select(Connection.id).where(Connection.organization_id == agent.organization_id)
        )
        kept_code = await session.scalar(
            select(OAuthCode.code_hash).where(OAuthCode.connection_id == connection_id)
        )
        kept = (
            await session.execute(
                select(OAuthTokenRow.access_hash, OAuthTokenRow.refresh_hash).where(
                    OAuthTokenRow.connection_id == connection_id
                )
            )
        ).one()
    assert kept_code == auth.hash_token(code)
    assert tuple(kept) == (
        auth.hash_token(tokens["access_token"]),
        auth.hash_token(tokens["refresh_token"]),
    )


@pytest.mark.parametrize(
    "url",
    [
        "http://example.com/a",
        "https://example.com:8443/a",
        "https://name:word@example.com/a",
        "https://127.0.0.1/a",
        "https://169.254.169.254/a",
        "https://10.0.0.1/a",
        "https://[::1]/a",
        "https://[::ffff:10.0.0.1]/a",
        "https://2130706433/a",
        "https://localhost/a",
        "https:///a",
    ],
)
async def test_an_address_inside_our_network_is_never_opened(url: str) -> None:
    with pytest.raises(web.WebError) as refused:
        await web.read(url)
    assert isinstance(refused.value.__cause__, web.WebError)
