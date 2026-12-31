from datetime import UTC, date, datetime, timedelta
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select, update

from app.agent import wakes
from app.agent.tools import WOKEN, Work
from app.agent.tools.plan import PLAN, Plan
from app.auth import service as auth
from app.chat import service as chat
from app.database import transaction
from app.errors import AppError
from app.jobs import service as jobs
from app.jobs.models import Job
from app.oauth.models import Connection
from app.organizations import repository as orgs_repo
from app.organizations.models import Role
from app.posts import service as posts
from app.posts import service_planning as planning
from app.updates import service as updates
from app.users import service as users

type Headers = dict[str, str]
SOON = datetime.now(UTC).date() + timedelta(days=5)


async def _sign_in(client: AsyncClient) -> tuple[UUID, Headers]:
    email = f"planning-{uuid4().hex[:8]}@example.com"
    async with transaction() as session:
        user = await users.create_if_missing(session, email)
        url = await auth.create_link_for_user(session, email)
    signed_in = await client.post("/auth/sessions", json={"token": url.split("#token=", 1)[1]})
    return user.id, {"Authorization": f"Bearer {signed_in.json()['data']['token']}"}


async def _start(client: AsyncClient) -> tuple[UUID, UUID, Headers]:
    user_id, headers = await _sign_in(client)
    made = await client.post("/organizations", headers=headers, json={"name": "Planning"})
    return UUID(made.json()["data"]["id"]), user_id, headers


async def _join(client: AsyncClient, organization_id: UUID) -> tuple[UUID, Headers]:
    user_id, headers = await _sign_in(client)
    async with transaction() as session:
        await orgs_repo.add_membership(session, organization_id, user_id, role=Role.MEMBER)
    return user_id, headers


async def _finish_work(organization_id: UUID, user_id: UUID, headline: str) -> UUID:
    async with transaction() as session:
        connection = Connection(organization_id=organization_id, user_id=user_id, name="Laptop")
        session.add(connection)
        await session.flush()
        sent, _ = await updates.send(session, connection, feature="Import", headline=headline)
        return sent.id


async def _list_jobs(kind: str, organization_id: UUID) -> list[Job]:
    async with transaction() as session:
        found = await session.scalars(
            select(Job)
            .where(Job.kind == kind, Job.organization_id == organization_id)
            .order_by(Job.id)
        )
        return list(found)


def _wake(organization_id: UUID, user_id: UUID) -> Work:
    return Work(organization_id, user_id, uuid4(), is_woken=True)


async def _book(work: Work, update_id: UUID, day: date = SOON) -> UUID:
    await PLAN.run(
        work, Plan(topic="The import", day=day, reason="Nothing that day", update_ids=[update_id])
    )
    async with transaction() as session:
        [action] = await chat.list_actions_of_run(
            session, work.organization_id, work.user_id, work.run
        )
    return action.target_id


async def test_ten_updates_are_one_wake_within_two_hours(client: AsyncClient) -> None:
    organization_id, user_id, headers = await _start(client)
    for number in range(10):
        await _finish_work(organization_id, user_id, f"Finished part {number}")
    [job] = await _list_jobs("agent.new_work", organization_id)
    assert timedelta(minutes=29) < job.run_at - job.created_at < timedelta(minutes=31)

    async with transaction() as session:
        await session.execute(
            update(Job)
            .where(Job.id == job.id)
            .values(created_at=func.now() - timedelta(minutes=110))
        )
    await _finish_work(organization_id, user_id, "One more")
    [late] = await _list_jobs("agent.new_work", organization_id)
    assert late.run_at - late.created_at == timedelta(hours=2)

    path = f"/organizations/{organization_id}/profile"
    turned = await client.patch(path, headers=headers, json={"writes_posts": False})
    assert turned.status_code == 200
    async with transaction() as session:
        await jobs.delete_waiting_for_member(session, organization_id, user_id)
    await _finish_work(organization_id, user_id, "Nobody should wake")
    assert await _list_jobs("agent.new_work", organization_id) == []


async def test_a_wake_only_plans_what_it_may(client: AsyncClient) -> None:
    organization_id, user_id, headers = await _start(client)
    work = _wake(organization_id, user_id)
    update_id = await _finish_work(organization_id, user_id, "Large files import whole")
    for refused in (
        Plan(topic="No reason", day=SOON, update_ids=[update_id]),
        Plan(topic="No updates", day=SOON, reason="Free"),
        Plan(topic="Too late", day=date(2020, 1, 1), reason="Free", update_ids=[update_id]),
    ):
        with pytest.raises(AppError):
            await PLAN.run(work, refused)

    post_id = await _book(work, update_id)
    assert len(await _list_jobs("agent.draft", organization_id)) == 1
    with pytest.raises(AppError, match="in a post already"):
        await PLAN.run(
            _wake(organization_id, user_id),
            Plan(topic="Again", day=SOON, reason="Free", update_ids=[update_id]),
        )

    later = SOON + timedelta(days=1)
    await PLAN.run(work, Plan(post_id=post_id, day=later, reason="Kabir has the other day"))
    path = f"/organizations/{organization_id}/posts/{post_id}"
    await client.patch(path, headers=headers, json={"day": (SOON + timedelta(2)).isoformat()})
    with pytest.raises(AppError, match="stays where it is"):
        await PLAN.run(work, Plan(post_id=post_id, day=later, reason="Better"))
    asked = Work(organization_id, user_id, uuid4())
    await PLAN.run(asked, Plan(post_id=post_id, day=later))
    opened = (await client.get(path, headers=headers)).json()["data"]
    assert (opened["day"], opened["day_reason"]) == (later.isoformat(), "")


async def test_planning_and_moving_can_be_undone(client: AsyncClient) -> None:
    organization_id, user_id, headers = await _start(client)
    work = _wake(organization_id, user_id)
    update_id = await _finish_work(organization_id, user_id, "Large files import whole")
    post_id = await _book(work, update_id)
    later = SOON + timedelta(days=1)
    await PLAN.run(work, Plan(post_id=post_id, day=later, reason="Kabir has the other day"))
    async with transaction() as session:
        booked, moved = await chat.list_actions_of_run(session, organization_id, user_id, work.run)
        message = await chat.save_unasked(
            session, organization_id, user_id, text="Planned one.", run=WOKEN
        )

    path = f"/organizations/{organization_id}"
    shown = (await client.get(f"{path}/messages", headers=headers)).json()["data"]["messages"]
    assert shown[0]["id"] == str(message.id)
    assert [action["kind"] for action in shown[0]["actions"]] == ["post_planned", "post_moved"]

    assert (
        await client.post(f"{path}/actions/{moved.id}/undo", headers=headers)
    ).status_code == 200
    opened = (await client.get(f"{path}/posts/{post_id}", headers=headers)).json()["data"]
    assert (opened["day"], opened["day_reason"]) == (SOON.isoformat(), "Nothing that day")
    assert (
        await client.post(f"{path}/actions/{booked.id}/undo", headers=headers)
    ).status_code == 200
    opened = (await client.get(f"{path}/posts/{post_id}", headers=headers)).json()["data"]
    assert opened["deleted_at"]
    async with transaction() as session:
        assert await planning.list_untold(session, organization_id, user_id) == []


async def test_only_one_of_two_close_posts_moves(client: AsyncClient) -> None:
    organization_id, first, _ = await _start(client)
    second, _ = await _join(client, organization_id)
    mine = await _book(
        _wake(organization_id, first), await _finish_work(organization_id, first, "Half of it")
    )
    theirs = await _book(
        _wake(organization_id, second),
        await _finish_work(organization_id, second, "The other half"),
        SOON + timedelta(days=2),
    )
    async with transaction() as session:
        for post_id in (mine, theirs, mine):
            await wakes.add_nearby(session, organization_id, post_id)
    [job] = await _list_jobs("agent.nearby", organization_id)
    assert job.user_id == second
    assert job.payload == {"post_id": str(theirs), "other_id": str(mine)}

    find = wakes.find_nearby(theirs, mine)
    work = _wake(organization_id, second)
    async with transaction() as session:
        assert await find(session, work, SOON)
        await planning.move(
            session, organization_id, second, theirs, SOON + timedelta(days=3), "Further away"
        )
        assert await find(session, work, SOON) is None


async def test_the_morning_looks_only_at_what_is_late(client: AsyncClient) -> None:
    organization_id, user_id, _ = await _start(client)
    work = _wake(organization_id, user_id)
    today = datetime.now(UTC).date()
    async with transaction() as session:
        assert await wakes.find_morning(session, work, today) is None
        await posts.create(
            session,
            organization_id,
            user_id,
            topic="Due tomorrow",
            day=today + timedelta(days=1),
        )
        reason = await wakes.find_morning(session, work, today)
    assert reason is not None
    assert "Due tomorrow, due tomorrow: wasn't written yet" in reason
    assert len(await _list_jobs("agent.draft", organization_id)) == 1
    async with transaction() as session:
        again = await wakes.find_morning(session, _wake(organization_id, user_id), today)
    assert again is not None
    assert "haven't told them" in again


async def test_the_clock_follows_each_time_zone(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    organization_id, lisbon, _ = await _start(client)
    tokyo, _ = await _join(client, organization_id)
    async with transaction() as session:
        await users.update_me(session, lisbon, time_zone="Europe/Lisbon")
        await users.update_me(session, tokyo, time_zone="Asia/Tokyo")

    async def read_due(now: datetime) -> set[tuple[UUID, str]]:
        class Clock(datetime):
            @classmethod
            def now(cls, tz: object = None) -> datetime:
                return now

        monkeypatch.setattr(wakes, "datetime", Clock)
        async with transaction() as session:
            return {
                (due.user_id, due.once_key.rsplit(":", 1)[1])
                for due in await wakes.find_mornings_due(session)
                if due.organization_id == organization_id
            }

    in_tokyo = datetime(2027, 1, 5, 8, 0, tzinfo=ZoneInfo("Asia/Tokyo")).astimezone(UTC)
    assert await read_due(in_tokyo - timedelta(minutes=1)) == set()
    assert await read_due(in_tokyo) == {(tokyo, "2027-01-05")}
    in_lisbon = datetime(2027, 1, 5, 8, 0, tzinfo=UTC)
    assert await read_due(in_lisbon) == {(tokyo, "2027-01-05"), (lisbon, "2027-01-05")}
    assert await read_due(in_lisbon + timedelta(hours=12)) == set()

    monkeypatch.undo()
    async with transaction() as session:
        await jobs.enqueue_clock_jobs(session)
        assert await jobs.enqueue_clock_jobs(session) == 0
