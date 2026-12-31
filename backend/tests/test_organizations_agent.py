from typing import Any
from uuid import UUID, uuid4

from httpx import AsyncClient

from app.agent.runs.reply import TOOLS
from app.agent.tools import Unheard, Work, use
from app.auth import service as auth
from app.chat.service import chat
from app.clients.model import ToolCall
from app.database import transaction
from app.organizations import repository as orgs_repo
from app.organizations.models import Role
from app.users import service as users

type Headers = dict[str, str]

LAUNCH = {"name": "Night boats", "day": "2030-01-07", "facts": "Every night at ten."}


async def _sign_in(client: AsyncClient) -> tuple[UUID, Headers]:
    email = f"agent-{uuid4().hex[:8]}@example.com"
    async with transaction() as session:
        user = await users.create_if_missing(session, email)
        url = await auth.create_link_for_user(session, email)
    signed_in = await client.post("/auth/sessions", json={"token": url.split("#token=", 1)[1]})
    return user.id, {"Authorization": f"Bearer {signed_in.json()['data']['token']}"}


async def _start(client: AsyncClient) -> tuple[UUID, UUID, Headers]:
    user_id, headers = await _sign_in(client)
    made = await client.post("/organizations", headers=headers, json={"name": "Harbour"})
    return UUID(made.json()["data"]["id"]), user_id, headers


async def _join(client: AsyncClient, organization_id: UUID, role: Role) -> tuple[UUID, Headers]:
    user_id, headers = await _sign_in(client)
    async with transaction() as session:
        await orgs_repo.add_membership(session, organization_id, user_id, role=role)
    return user_id, headers


async def _ask(work: Work, name: str, given: dict[str, Any]) -> str:
    call = ToolCall("1", name, given)
    return (await use(TOOLS, work, call, Unheard(), [], most_bytes=4000)).text


async def _undo(client: AsyncClient, work: Work, headers: Headers) -> int:
    async with transaction() as session:
        [action] = await chat.list_actions_of_run(
            session, work.organization_id, work.user_id, work.run
        )
    path = f"/organizations/{work.organization_id}/actions/{action.id}/undo"
    return (await client.post(path, headers=headers)).status_code


async def _read(client: AsyncClient, path: str, headers: Headers) -> dict[str, Any]:
    answer = await client.get(path, headers=headers)
    assert answer.status_code == 200, answer.text
    return answer.json()["data"]


async def test_the_agent_may_only_what_the_person_may(client: AsyncClient) -> None:
    organization_id, _, owner = await _start(client)
    path = f"/organizations/{organization_id}"
    launch = await client.post(f"{path}/launches", headers=owner, json=LAUNCH)
    launch_id = launch.json()["data"]["id"]
    post = await client.post(f"{path}/posts", headers=owner, json={"topic": "The harbour"})
    post_id = post.json()["data"]["id"]
    owner_email = (await _read(client, "/me", owner))["email"]
    member_id, _ = await _join(client, organization_id, Role.MEMBER)
    admin_id, admin = await _join(client, organization_id, Role.ADMIN)
    before = [
        await _read(client, page, owner)
        for page in (path, f"{path}/teams", f"{path}/members", f"{path}/launches/{launch_id}")
    ]

    for name, given in (
        ("update_organization", {"writing_rules": "No jokes"}),
        ("update_member", {"person": "me", "role": "admin"}),
        ("update_member", {"person": owner_email, "job_title": "Cook"}),
        ("update_team", {"name": "Dock"}),
        ("update_launch", {"launch_id": launch_id, "delete": True}),
        ("update_launch_part", {"launch_id": launch_id, "person": "me", "do": "add"}),
        ("update_post", {"post_id": post_id, "deleted": True}),
    ):
        work = Work(organization_id, member_id, uuid4())
        assert "card" not in await _ask(work, name, given), name
        async with transaction() as session:
            done = await chat.list_actions_of_run(session, organization_id, member_id, work.run)
        assert done == []
    promoted = {"person": "me", "role": "owner"}
    assert "card" not in await _ask(
        Work(organization_id, admin_id, uuid4()), "update_member", promoted
    )
    assert "card" not in await _ask(
        Work(organization_id, admin_id, uuid4()),
        "update_member",
        {"person": owner_email, "role": "member"},
    )
    assert before == [
        await _read(client, page, owner)
        for page in (path, f"{path}/teams", f"{path}/members", f"{path}/launches/{launch_id}")
    ]
    assert (await _read(client, f"{path}/posts/{post_id}", owner))["topic"] == "The harbour"

    elsewhere_id, stranger_id, _ = await _start(client)
    outside = Work(elsewhere_id, stranger_id, uuid4())
    for name, given in (
        ("update_post", {"post_id": post_id, "deleted": True}),
        ("comment", {"do": "add", "post_id": post_id, "text": "Hi"}),
        ("update_launch", {"launch_id": launch_id, "delete": True}),
    ):
        assert "card" not in await _ask(outside, name, given), name
    assert "card" in await _ask(
        Work(organization_id, admin_id, uuid4()), "update_team", {"name": "Dock"}
    )
    assert "Dock" in str(await _read(client, f"{path}/teams", admin))


async def test_undo_puts_back_only_what_did_not_change_since(client: AsyncClient) -> None:
    organization_id, _, owner = await _start(client)
    path = f"/organizations/{organization_id}"
    admin_id, admin = await _join(client, organization_id, Role.ADMIN)

    async def change(name: str, given: dict[str, Any]) -> Work:
        work = Work(organization_id, admin_id, uuid4())
        assert "card" in await _ask(work, name, given)
        return work

    post = await client.post(f"{path}/posts", headers=admin, json={"topic": "The harbour"})
    post_path = f"{path}/posts/{post.json()['data']['id']}"
    deleted = await change("update_post", {"post_id": post.json()["data"]["id"], "deleted": True})
    assert await _undo(client, deleted, admin) == 200
    assert (await _read(client, post_path, admin))["topic"] == "The harbour"
    assert await _undo(client, deleted, admin) == 409

    profile = await change("update_profile", {"job_title": "Pilot", "banned_words": ["synergy"]})
    kept = await _read(client, f"{path}/profile", admin)
    assert (kept["job_title"], kept["banned_words"]) == ("Pilot", ["synergy"])
    await client.patch(f"{path}/profile", headers=admin, json={"job_title": "Captain"})
    assert await _undo(client, profile, admin) == 409
    assert (await _read(client, f"{path}/profile", admin))["job_title"] == "Captain"

    first = await change("update_organization", {"private_words": ["Acme"]})
    assert await _undo(client, first, owner) == 404
    assert await _undo(client, first, admin) == 200
    assert (await _read(client, path, owner))["private_words"] == []

    second = await change("update_organization", {"writing_rules": "No jokes"})
    lowered = await client.patch(
        f"{path}/members/{admin_id}", headers=owner, json={"role": "member"}
    )
    assert lowered.status_code == 200
    assert await _undo(client, second, admin) == 403
    assert (await _read(client, path, owner))["writing_rules"] == "No jokes"
