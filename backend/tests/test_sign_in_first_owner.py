from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy import select, text

from app.auth import service as auth
from app.auth.models import LoginLink
from app.config import get_settings
from app.database import transaction
from app.users import service as users


@pytest.fixture(autouse=True)
async def nobody_yet() -> None:
    async with transaction() as session:
        await session.execute(text("TRUNCATE users, login_links CASCADE"))


async def _ask(client: AsyncClient, email: str) -> str | None:
    response = await client.post("/auth/links", json={"email": email})
    assert response.status_code == 204
    async with transaction() as session:
        link_id = await session.scalar(select(LoginLink.id).where(LoginLink.email == email))
        assert link_id is not None
        prepared = await auth.prepare_link_email(session, link_id)
    return prepared[1].split("#token=", 1)[1] if prepared else None


async def test_the_owner_signs_in_on_a_new_server_and_makes_the_organization(
    client: AsyncClient,
) -> None:
    owner = get_settings().owner_email
    token = await _ask(client, owner)
    assert token is not None
    async with transaction() as session:
        assert not await users.any_exist(session)

    signed_in = await client.post("/auth/sessions", json={"token": token})
    assert signed_in.status_code == 201
    headers = {"Authorization": f"Bearer {signed_in.json()['data']['token']}"}
    me = await client.get("/me", headers=headers)
    assert me.json()["data"]["email"] == owner
    assert me.json()["data"]["organizations"] == []

    created = await client.post("/organizations", headers=headers, json={"name": "Acme"})
    assert created.status_code == 201
    me = await client.get("/me", headers=headers)
    assert me.json()["data"]["organizations"][0]["role"] == "owner"


async def test_nobody_else_gets_a_link_on_a_new_server(client: AsyncClient) -> None:
    assert await _ask(client, f"stranger-{uuid4().hex[:8]}@example.com") is None


async def test_the_owner_address_means_nothing_once_someone_is_there(client: AsyncClient) -> None:
    owner = get_settings().owner_email
    token = await _ask(client, owner)
    assert token is not None
    async with transaction() as session:
        await users.create_if_missing(session, "someone@example.com")

    late = await client.post("/auth/sessions", json={"token": token})
    assert late.status_code == 410
    async with transaction() as session:
        await session.execute(text("DELETE FROM login_links"))
    assert await _ask(client, owner) is None
