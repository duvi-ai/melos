from datetime import UTC, date, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from httpx import AsyncClient
from sqlalchemy import select, update

from app.auth import service as auth
from app.database import transaction
from app.jobs.models import Job
from app.launches import service_parts
from app.organizations import repository as orgs_repo
from app.organizations.models import Role
from app.posts import service as posts
from app.posts import service_drafts as drafts
from app.posts import service_planning as planning
from app.users import service as users

type Headers = dict[str, str]


def _next_monday() -> date:
    today = datetime.now(UTC).date()
    return today + timedelta(days=14 - today.weekday())


MONDAY = _next_monday()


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


async def _launch(
    client: AsyncClient, path: str, headers: Headers, day: date = MONDAY
) -> dict[str, Any]:
    body = {"name": "Call handover", "day": day.isoformat(), "facts": "Works on every plan."}
    made = await client.post(f"{path}/launches", headers=headers, json=body)
    assert made.status_code == 201, made.text
    return made.json()["data"]


async def _add(client: AsyncClient, launch: str, headers: Headers, user_id: UUID) -> dict[str, Any]:
    added = await client.post(f"{launch}/people", headers=headers, json={"user_id": str(user_id)})
    assert added.status_code == 200, added.text
    return next(
        post for post in added.json()["data"]["posts"] if post["person"]["id"] == str(user_id)
    )


async def _type(client: AsyncClient, path: str, headers: Headers, post_id: str) -> None:
    saved = await client.put(
        f"{path}/posts/{post_id}/text",
        headers=headers,
        json={"text": "My own words", "based_on": None},
    )
    assert saved.status_code == 200


async def _count_drafts(organization_id: UUID, post_id: str) -> int:
    async with transaction() as session:
        found = await session.scalars(
            select(Job).where(Job.kind == "agent.draft", Job.organization_id == organization_id)
        )
        return sum(job.payload["post_id"] == post_id for job in found)


async def _read_told(client: AsyncClient, path: str, headers: Headers) -> str:
    chat = await client.get(f"{path}/messages", headers=headers)
    assert chat.status_code == 200, chat.text
    return "\n".join(message["text"] for message in chat.json()["data"]["messages"])


async def _stop_planning(launch_id: str) -> None:
    async with transaction() as session:
        await session.execute(
            update(Job)
            .where(Job.once_key == f"launch:{launch_id}")
            .values(state="stopped", finished_at=datetime.now(UTC))
        )


async def test_only_who_leads_runs_a_launch(client: AsyncClient) -> None:
    organization_id, owner_id, _ = await _start(client)
    path = f"/organizations/{organization_id}"
    member_id, member = await _join(client, organization_id)
    _, lead = await _join(client, organization_id, Role.LEAD)

    made = await _launch(client, path, lead)
    launch = f"{path}/launches/{made['id']}"
    post = await _add(client, launch, lead, member_id)
    part = f"{launch}/posts/{post['id']}"
    for refused in (
        await client.post(
            f"{path}/launches",
            headers=member,
            json={"name": "Mine", "day": MONDAY.isoformat(), "facts": "x"},
        ),
        await client.patch(launch, headers=member, json={"name": "Mine"}),
        await client.delete(launch, headers=member),
        await client.post(f"{launch}/plan", headers=member),
        await client.post(f"{launch}/people", headers=member, json={"user_id": str(owner_id)}),
        await client.patch(part, headers=member, json={"topic": "Mine"}),
        await client.delete(part, headers=member),
    ):
        assert refused.status_code == 403
    seen = await client.get(f"{path}/launches", headers=member)
    assert [one["id"] for one in seen.json()["data"]["launches"]] == [made["id"]]

    text = await client.put(
        f"{path}/posts/{post['id']}/text", headers=lead, json={"text": "Mine", "based_on": None}
    )
    assert text.json()["error"]["code"] == "NOT_YOUR_POST"

    _, stranger = await _sign_in(client)
    assert (await client.get(launch, headers=stranger)).status_code == 404
    other_id, _, other = await _start(client)
    elsewhere = f"/organizations/{other_id}/launches/{made['id']}"
    for method in ("GET", "DELETE"):
        assert (await client.request(method, elsewhere, headers=other)).status_code == 404


async def test_a_launch_needs_a_name_facts_and_a_day_to_come(client: AsyncClient) -> None:
    organization_id, _, owner = await _start(client)
    good = {"name": "Call handover", "day": MONDAY.isoformat(), "facts": "Works."}
    for wrong in (
        {"name": " "},
        {"name": "x" * 81},
        {"facts": ""},
        {"facts": "x" * 2001},
        {"day": "2020-01-01"},
    ):
        made = await client.post(
            f"/organizations/{organization_id}/launches", headers=owner, json=good | wrong
        )
        assert made.status_code == 422


async def test_someone_gets_their_first_free_day_once(client: AsyncClient) -> None:
    organization_id, owner_id, owner = await _start(client)
    path = f"/organizations/{organization_id}"
    member_id, member = await _join(client, organization_id)
    quiet_id, quiet = await _join(client, organization_id)
    await client.post(f"{path}/posts", headers=member, json={"day": MONDAY.isoformat()})
    await client.patch(f"{path}/profile", headers=quiet, json={"writes_posts": False})
    made = await _launch(client, path, owner)
    launch = f"{path}/launches/{made['id']}"

    post = await _add(client, launch, owner, member_id)
    assert post["day"] == (MONDAY + timedelta(days=1)).isoformat()
    assert post["is_writing"] is True
    assert "Call handover" in await _read_told(client, path, member)
    await _add(client, launch, owner, owner_id)
    assert await _read_told(client, path, owner) == ""

    for user_id, code in (
        (member_id, "ALREADY_IN_LAUNCH"),
        (quiet_id, "WRITES_NO_POSTS"),
        (uuid4(), "MEMBER_NOT_FOUND"),
    ):
        refused = await client.post(
            f"{launch}/people", headers=owner, json={"user_id": str(user_id)}
        )
        assert refused.json()["error"]["code"] == code

    async with transaction() as session:
        [row] = await posts.list_by_ids(session, organization_id, [UUID(post["id"])])
        assert not planning.is_movable(row[0])


async def test_new_facts_reach_only_untouched_posts(client: AsyncClient) -> None:
    organization_id, _, owner = await _start(client)
    path = f"/organizations/{organization_id}"
    first_id, first = await _join(client, organization_id)
    second_id, second = await _join(client, organization_id)
    launch = f"{path}/launches/{(await _launch(client, path, owner))['id']}"
    untouched = await _add(client, launch, owner, first_id)
    edited = await _add(client, launch, owner, second_id)
    await _type(client, path, second, edited["id"])

    same = await client.patch(launch, headers=owner, json={"facts": "Works on every plan."})
    assert same.status_code == 200
    assert await _count_drafts(organization_id, untouched["id"]) == 1
    changed = await client.patch(launch, headers=owner, json={"facts": "Only on the large plan."})
    assert changed.json()["data"]["facts"] == "Only on the large plan."
    assert await _count_drafts(organization_id, untouched["id"]) == 2
    assert await _count_drafts(organization_id, edited["id"]) == 1
    assert "I left it alone" in await _read_told(client, path, second)
    assert "I left it alone" not in await _read_told(client, path, first)


async def test_posts_move_along_with_the_launch(client: AsyncClient) -> None:
    organization_id, owner_id, owner = await _start(client)
    path = f"/organizations/{organization_id}"
    member_id, member = await _join(client, organization_id)
    launch = f"{path}/launches/{(await _launch(client, path, owner))['id']}"
    own = await _add(client, launch, owner, owner_id)
    theirs = await _add(client, launch, owner, member_id)
    friday = MONDAY + timedelta(days=4)
    part = f"{launch}/posts/{theirs['id']}"
    early = {"day": (MONDAY - timedelta(days=1)).isoformat()}
    assert (await client.patch(part, headers=owner, json=early)).status_code == 422
    moved = await client.patch(part, headers=owner, json={"day": friday.isoformat()})
    assert moved.status_code == 200

    thursday = MONDAY + timedelta(days=3)
    changed = await client.patch(launch, headers=owner, json={"day": thursday.isoformat()})
    days = {post["id"]: post["day"] for post in changed.json()["data"]["posts"]}
    assert days == {
        own["id"]: thursday.isoformat(),
        theirs["id"]: (thursday + timedelta(days=6)).isoformat(),
    }
    assert "moved to" in await _read_told(client, path, member)
    history = await client.get(f"{path}/posts/{theirs['id']}/history", headers=member)
    assert {entry["person"]["id"] for entry in history.json()["data"]["history"]} == {str(owner_id)}
    opened = await client.get(f"{path}/posts/{theirs['id']}", headers=member)
    assert opened.json()["data"]["day_reason"] == service_parts.DAY_REASON


async def test_a_changed_part_is_written_again_unless_edited(client: AsyncClient) -> None:
    organization_id, owner_id, owner = await _start(client)
    path = f"/organizations/{organization_id}"
    member_id, member = await _join(client, organization_id)
    launch = f"{path}/launches/{(await _launch(client, path, owner))['id']}"
    post = await _add(client, launch, owner, member_id)
    own = await _add(client, launch, owner, owner_id)
    part = f"{launch}/posts/{post['id']}"

    changed = await client.patch(part, headers=owner, json={"topic": "What support asked for"})
    assert changed.status_code == 200
    assert await _count_drafts(organization_id, post["id"]) == 2
    same = await client.patch(
        f"{launch}/posts/{own['id']}", headers=owner, json={"topic": "what support asked for"}
    )
    assert same.json()["error"]["code"] == "SAME_PART"

    await _type(client, path, member, post["id"])
    await client.patch(part, headers=owner, json={"topic": "Why we built it"})
    assert await _count_drafts(organization_id, post["id"]) == 2
    assert "Why we built it" in await _read_told(client, path, member)

    await client.post(f"{path}/posts/{post['id']}/posted", headers=member)
    late = await client.patch(part, headers=owner, json={"topic": "Something else"})
    assert late.json()["error"]["code"] == "ALREADY_POSTED"


async def test_who_worked_on_a_post_keeps_it(client: AsyncClient) -> None:
    organization_id, _, owner = await _start(client)
    path = f"/organizations/{organization_id}"
    first_id, first = await _join(client, organization_id)
    second_id, second = await _join(client, organization_id)
    launch = f"{path}/launches/{(await _launch(client, path, owner))['id']}"
    untouched = await _add(client, launch, owner, first_id)
    edited = await _add(client, launch, owner, second_id)
    await _type(client, path, second, edited["id"])

    for post in (untouched, edited):
        left = await client.delete(f"{launch}/posts/{post['id']}", headers=owner)
        assert left.status_code == 200
    assert left.json()["data"]["posts"] == []
    gone = await client.get(f"{path}/posts/{untouched['id']}", headers=first)
    assert gone.json()["data"]["deleted_at"] is not None
    kept = await client.get(f"{path}/posts/{edited['id']}", headers=second)
    assert kept.json()["data"]["deleted_at"] is None
    assert "it was deleted" in await _read_told(client, path, first)
    assert "stays in Write" in await _read_told(client, path, second)
    back = await client.post(f"{path}/posts/{untouched['id']}/recover", headers=first)
    assert back.status_code == 200

    again = await _add(client, launch, owner, first_id)
    assert (await client.delete(launch, headers=owner)).status_code == 204
    assert (await client.get(launch, headers=owner)).status_code == 404
    gone = await client.get(f"{path}/posts/{again['id']}", headers=first)
    assert gone.json()["data"]["deleted_at"] is not None


async def test_who_leaves_takes_the_part_along(client: AsyncClient) -> None:
    organization_id, _, owner = await _start(client)
    path = f"/organizations/{organization_id}"
    member_id, _ = await _join(client, organization_id)
    launch = f"{path}/launches/{(await _launch(client, path, owner))['id']}"
    await _add(client, launch, owner, member_id)
    left = await client.delete(f"{path}/members/{member_id}", headers=owner)
    assert left.status_code == 204
    assert (await client.get(launch, headers=owner)).json()["data"]["posts"] == []


async def test_a_plan_that_failed_can_be_tried_again(client: AsyncClient) -> None:
    organization_id, _, owner = await _start(client)
    path = f"/organizations/{organization_id}"
    made = await _launch(client, path, owner)
    assert (made["is_planning"], made["has_failed"]) == (True, False)
    launch = f"{path}/launches/{made['id']}"
    await _stop_planning(made["id"])
    failed = (await client.get(launch, headers=owner)).json()["data"]
    assert (failed["is_planning"], failed["has_failed"]) == (False, True)
    again = (await client.post(f"{launch}/plan", headers=owner)).json()["data"]
    assert (again["is_planning"], again["has_failed"]) == (True, False)


async def test_launches_come_in_pages_by_day(client: AsyncClient) -> None:
    organization_id, _, owner = await _start(client)
    path = f"/organizations/{organization_id}"
    days = [MONDAY + timedelta(days=number) for number in (3, 0, 0, 9)]
    for day in days:
        await _launch(client, path, owner, day)
    seen: list[dict[str, Any]] = []
    offset = ""
    while True:
        page = await client.get(f"{path}/launches?limit=1{offset}", headers=owner)
        data = page.json()["data"]
        seen += data["launches"]
        if not data["has_more"]:
            break
        offset = f"&offset_id={data['next_offset_id']}"
    assert [one["day"] for one in seen] == [day.isoformat() for day in sorted(days, reverse=True)]
    assert len({one["id"] for one in seen}) == 4


async def test_a_draft_names_a_part_without_a_topic(client: AsyncClient) -> None:
    organization_id, owner_id, owner = await _start(client)
    path = f"/organizations/{organization_id}"
    launch = f"{path}/launches/{(await _launch(client, path, owner))['id']}"
    post = await _add(client, launch, owner, owner_id)
    for topic, text in (("What the caller hears", "First"), ("Another", "Second")):
        async with transaction() as session:
            opened = await posts.get(session, organization_id, owner_id, UUID(post["id"]))
            await drafts.save(
                session,
                organization_id,
                owner_id,
                UUID(post["id"]),
                text,
                topic=topic,
                update_ids=[],
                based_on=None if opened.version is None else drafts.versions.see(opened.version),
                question=None,
            )
    [row] = (await client.get(launch, headers=owner)).json()["data"]["posts"]
    assert row["topic"] == "What the caller hears"
    found = await client.get(f"{path}/posts?query=caller", headers=owner)
    assert [one["id"] for one in found.json()["data"]["posts"]] == [post["id"]]
