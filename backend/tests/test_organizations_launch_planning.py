from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from httpx import AsyncClient
from sqlalchemy import update

from app.agent.tools import Unheard, Work, use
from app.agent.tools.launches.add_launch import ADD_LAUNCH
from app.auth import service as auth
from app.clients.model import ToolCall
from app.database import transaction
from app.jobs import service as jobs
from app.jobs.models import Job
from app.launches import service as launches
from app.organizations import repository as orgs_repo
from app.organizations.models import Role
from app.users import service as users

type Headers = dict[str, str]

TODAY = datetime.now(UTC).date()
LAUNCH = {
    "name": "Call handover",
    "day": (TODAY + timedelta(days=14 - TODAY.weekday())).isoformat(),
    "facts": "Works on every plan.",
}


async def _sign_in(client: AsyncClient) -> tuple[UUID, Headers]:
    email = f"launches-{uuid4().hex[:8]}@example.com"
    async with transaction() as session:
        user = await users.create_if_missing(session, email)
        url = await auth.create_link_for_user(session, email)
    signed_in = await client.post("/auth/sessions", json={"token": url.split("#token=", 1)[1]})
    return user.id, {"Authorization": f"Bearer {signed_in.json()['data']['token']}"}


async def _start(client: AsyncClient) -> tuple[UUID, UUID, Headers]:
    user_id, headers = await _sign_in(client)
    made = await client.post("/organizations", headers=headers, json={"name": "Launches"})
    return UUID(made.json()["data"]["id"]), user_id, headers


async def _join(
    client: AsyncClient, organization_id: UUID, role: Role = Role.MEMBER
) -> tuple[UUID, Headers]:
    user_id, headers = await _sign_in(client)
    async with transaction() as session:
        await orgs_repo.add_membership(session, organization_id, user_id, role=role)
    return user_id, headers


async def _launch(client: AsyncClient, path: str, headers: Headers) -> dict[str, Any]:
    made = await client.post(f"{path}/launches", headers=headers, json=LAUNCH)
    assert made.status_code == 201, made.text
    return made.json()["data"]


async def _ask(work: Work) -> str:
    call = ToolCall("1", ADD_LAUNCH.name, LAUNCH)
    return (await use([ADD_LAUNCH], work, call, Unheard(), [], most_bytes=2000)).text


async def _hold_plan(launch_id: str) -> Job:
    async with transaction() as session:
        result = await session.execute(
            update(Job)
            .where(Job.once_key == f"launch:{launch_id}")
            .values(state="running", held_by="worker", attempts=1)
            .returning(Job)
        )
        return result.scalar_one()


async def test_a_launch_says_whose_updates_it_reads_and_when_it_tries_again(
    client: AsyncClient,
) -> None:
    organization_id, owner_id, owner = await _start(client)
    path = f"/organizations/{organization_id}"
    _, member = await _join(client, organization_id)
    made = await _launch(client, path, owner)
    assert (made["considered"], made["retry_at"]) == ([], None)
    launch = f"{path}/launches/{made['id']}"
    job = await _hold_plan(made["id"])
    async with transaction() as session:
        await launches.tell_considered(
            session, organization_id, UUID(made["id"]), job.id, "worker", [owner_id]
        )
    deciding = (await client.get(launch, headers=member)).json()["data"]
    assert [person["id"] for person in deciding["considered"]] == [str(owner_id)]
    assert (deciding["is_planning"], deciding["retry_at"]) == (True, None)

    async with transaction() as session:
        assert await jobs.release(session, job, "worker", delay_seconds=600, error="timeout")
    waiting = (await client.get(launch, headers=member)).json()["data"]
    assert waiting["is_planning"]
    assert datetime.fromisoformat(waiting["retry_at"]) > datetime.now(UTC) + timedelta(minutes=9)
    assert (await client.post(f"{launch}/plan", headers=member)).status_code == 403
    now = (await client.post(f"{launch}/plan", headers=owner)).json()["data"]
    assert (now["is_planning"], now["retry_at"]) == (True, None)


async def test_the_agent_adds_a_launch_only_for_who_leads(client: AsyncClient) -> None:
    organization_id, _, owner = await _start(client)
    path = f"/organizations/{organization_id}"
    member_id, _ = await _join(client, organization_id)
    lead_id, _ = await _join(client, organization_id, Role.LEAD)
    refused = await _ask(Work(organization_id, member_id, uuid4()))
    assert "Only a team lead" in refused
    listed = await client.get(f"{path}/launches", headers=owner)
    assert listed.json()["data"]["launches"] == []

    work = Work(organization_id, lead_id, uuid4())
    assert "Added for" in await _ask(work)
    assert "already did" in await _ask(work)
    [added] = (await client.get(f"{path}/launches", headers=owner)).json()["data"]["launches"]
    assert (added["name"], added["is_planning"]) == ("Call handover", True)
