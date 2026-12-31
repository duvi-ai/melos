import asyncio
import re
from uuid import UUID, uuid4

from fastapi.routing import APIRoute, iter_route_contexts
from httpx import AsyncClient
from sqlalchemy import func, select

from app.auth import service as auth
from app.database import transaction
from app.jobs.models import Job
from app.main import app
from app.oauth.models import Connection
from app.organizations import repository as orgs_repo
from app.organizations.models import Invite, Membership, Organization, Role, Team
from app.posts import service as posts
from app.search import service as search
from app.updates import service as updates
from app.updates import service_search as ranked
from app.users import service as users


async def _make_user_and_token(client: AsyncClient) -> tuple[UUID, str, str]:
    email = f"org-{uuid4().hex[:8]}@example.com"
    async with transaction() as session:
        user = await users.create_if_missing(session, email)
        url = await auth.create_link_for_user(session, email)
        user_id = user.id
    resp = await client.post("/auth/sessions", json={"token": url.split("#token=", 1)[1]})
    assert resp.status_code == 201
    return user_id, email, str(resp.json()["data"]["token"])


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _body_for(method: str, path: str) -> dict[str, object] | None:
    if method in {"GET", "HEAD", "OPTIONS"}:
        return None
    if path.endswith("/invites") and method == "POST":
        return {"email": "nobody@example.com", "role": "member"}
    if path.endswith("/teams") or path.endswith("/teams/{team_id}"):
        return {"name": "Core"}
    if "/notes" in path or "/voice-samples" in path:
        return {"text": "Hello"}
    if path.endswith("/connections") or path.endswith("/connections/{connection_id}"):
        return {"name": "Claude Code"}
    if path.endswith("/posts/{post_id}/text"):
        return {"text": "Hello", "based_on": None}
    if path.endswith("/posts/{post_id}/answer"):
        return {"text": "Hello"}
    if path.endswith(("/posts/{post_id}/comments", "/comments/{comment_id}/replies")):
        return {"text": "Hello"}
    if path.endswith("/comments/{comment_id}") and method == "PATCH":
        return {"text": "Hello"}
    if path.endswith("/organizations/{organization_id}") and method == "DELETE":
        return {"name": "Target"}
    if path.endswith("/members/{user_id}") and method == "PATCH":
        return {"job_title": "Engineer"}
    if path.endswith("/organizations/{organization_id}") and method == "PATCH":
        return {"name": "Renamed"}
    return {}


async def test_every_organization_route_returns_404_to_another_organization(
    client: AsyncClient,
) -> None:
    _, _, owner_token = await _make_user_and_token(client)
    _, _, outsider_token = await _make_user_and_token(client)

    target_org = await client.post(
        "/organizations",
        headers=_headers(owner_token),
        json={"name": f"Target-{uuid4().hex[:6]}"},
    )
    assert target_org.status_code == 201
    target_org_id = str(target_org.json()["data"]["id"])

    outsider_org = await client.post(
        "/organizations",
        headers=_headers(outsider_token),
        json={"name": f"Outsider-{uuid4().hex[:6]}"},
    )
    assert outsider_org.status_code == 201

    checked = 0
    for ctx in iter_route_contexts(app.routes):
        route = ctx.route
        if not isinstance(route, APIRoute) or "{organization_id}" not in route.path:
            continue
        url = re.sub(
            r"\{([a-z_]+)\}",
            lambda m: target_org_id if m.group(1) == "organization_id" else str(uuid4()),
            route.path,
        )
        for method in sorted(route.methods or ()):
            if method in {"HEAD", "OPTIONS"}:
                continue
            checked += 1
            body = _body_for(method, route.path)
            response = await client.request(
                method,
                url,
                headers=_headers(outsider_token),
                json=body,
            )
            assert response.status_code == 404, (
                f"{method} {route.path} returned {response.status_code}"
            )
            assert response.json()["error"]["code"] == "ORGANIZATION_NOT_FOUND"

    assert checked >= 10


async def test_role_rules_and_last_owner_race(client: AsyncClient) -> None:
    owner1_id, _, owner1_token = await _make_user_and_token(client)
    owner2_id, _, owner2_token = await _make_user_and_token(client)
    admin_id, _, admin_token = await _make_user_and_token(client)
    member_id, _, member_token = await _make_user_and_token(client)

    org_resp = await client.post(
        "/organizations",
        headers=_headers(owner1_token),
        json={"name": f"Roles-{uuid4().hex[:6]}"},
    )
    org_id = UUID(org_resp.json()["data"]["id"])

    async with transaction() as session:
        user2 = await users.get_by_id(session, owner2_id)
        admin_user = await users.get_by_id(session, admin_id)
        member_user = await users.get_by_id(session, member_id)
        assert user2 is not None
        assert admin_user is not None
        assert member_user is not None
        await orgs_repo.add_membership(session, org_id, owner2_id, role=Role.OWNER)
        await orgs_repo.add_membership(session, org_id, admin_id, role=Role.ADMIN)
        await orgs_repo.add_membership(session, org_id, member_id, role=Role.MEMBER)

    own_role = await client.patch(
        f"/organizations/{org_id}/members/{admin_id}",
        headers=_headers(admin_token),
        json={"role": "owner"},
    )
    assert own_role.status_code == 409
    assert own_role.json()["error"]["code"] == "OWN_ROLE"

    self_title = await client.patch(
        f"/organizations/{org_id}/members/{member_id}",
        headers=_headers(member_token),
        json={"job_title": "Backend Engineer"},
    )
    assert self_title.status_code == 200
    assert self_title.json()["data"]["job_title"] == "Backend Engineer"

    admin_to_lead = await client.patch(
        f"/organizations/{org_id}/members/{member_id}",
        headers=_headers(admin_token),
        json={"role": "lead"},
    )
    assert admin_to_lead.status_code == 200
    assert admin_to_lead.json()["data"]["role"] == "lead"

    admin_to_admin = await client.patch(
        f"/organizations/{org_id}/members/{member_id}",
        headers=_headers(admin_token),
        json={"role": "admin"},
    )
    assert admin_to_admin.status_code == 403

    admin_touch_owner = await client.patch(
        f"/organizations/{org_id}/members/{owner1_id}",
        headers=_headers(admin_token),
        json={"role": "member"},
    )
    assert admin_touch_owner.status_code == 403

    me = await client.get("/me", headers=_headers(member_token))
    assert me.status_code == 200
    assert me.json()["data"]["organizations"][0]["id"] == str(org_id)
    assert me.json()["data"]["organizations"][0]["role"] == "lead"
    assert me.json()["data"]["organizations"][0]["job_title"] == "Backend Engineer"

    race = await asyncio.gather(
        client.delete(
            f"/organizations/{org_id}/members/{owner2_id}",
            headers=_headers(owner1_token),
        ),
        client.delete(
            f"/organizations/{org_id}/members/{owner1_id}",
            headers=_headers(owner2_token),
        ),
    )
    statuses = sorted(resp.status_code for resp in race)
    assert statuses in ([204, 409], [204, 401], [204, 404])
    if statuses == [204, 409]:
        conflict = next(resp for resp in race if resp.status_code == 409)
        assert conflict.json()["error"]["code"] == "LAST_OWNER"
    elif statuses == [204, 404]:
        missing = next(resp for resp in race if resp.status_code == 404)
        assert missing.json()["error"]["code"] == "ORGANIZATION_NOT_FOUND"

    async with transaction() as session:
        owners_left = (
            await session.execute(
                select(func.count())
                .select_from(Membership)
                .where(
                    Membership.organization_id == org_id,
                    Membership.role == Role.OWNER.value,
                )
            )
        ).scalar_one()
    assert owners_left == 1

    last_owner_id = owner1_id if race[1].status_code in (401, 404, 409) else owner2_id
    last_owner_token = owner1_token if last_owner_id == owner1_id else owner2_token
    self_remove = await client.delete(
        f"/organizations/{org_id}/members/{last_owner_id}",
        headers=_headers(last_owner_token),
    )
    assert self_remove.status_code == 409
    assert self_remove.json()["error"]["code"] == "LAST_OWNER"


async def test_deleting_an_organization_requires_name_and_cascades(client: AsyncClient) -> None:
    _, _, owner_token = await _make_user_and_token(client)
    name = f"Cascade-{uuid4().hex[:6]}"
    org_resp = await client.post(
        "/organizations",
        headers=_headers(owner_token),
        json={"name": name},
    )
    org_id = UUID(org_resp.json()["data"]["id"])

    team = await client.post(
        f"/organizations/{org_id}/teams",
        headers=_headers(owner_token),
        json={"name": "Platform"},
    )
    assert team.status_code == 201
    invite = await client.post(
        f"/organizations/{org_id}/invites",
        headers=_headers(owner_token),
        json={"email": f"inv-{uuid4().hex[:6]}@example.com", "role": "member"},
    )
    assert invite.status_code == 201

    wrong = await client.request(
        "DELETE",
        f"/organizations/{org_id}",
        headers=_headers(owner_token),
        json={"name": "Wrong"},
    )
    assert wrong.status_code == 403

    deleted = await client.request(
        "DELETE",
        f"/organizations/{org_id}",
        headers=_headers(owner_token),
        json={"name": name},
    )
    assert deleted.status_code == 204

    async with transaction() as session:
        assert (
            await session.execute(
                select(func.count()).select_from(Organization).where(Organization.id == org_id)
            )
        ).scalar_one() == 0
        assert (
            await session.execute(
                select(func.count()).select_from(Team).where(Team.organization_id == org_id)
            )
        ).scalar_one() == 0
        assert (
            await session.execute(
                select(func.count()).select_from(Invite).where(Invite.organization_id == org_id)
            )
        ).scalar_one() == 0
        assert (
            await session.execute(
                select(func.count()).select_from(Job).where(Job.organization_id == org_id)
            )
        ).scalar_one() == 0


async def test_sixty_members_page_without_gaps_or_duplicates(client: AsyncClient) -> None:
    _, _, owner_token = await _make_user_and_token(client)
    org_resp = await client.post(
        "/organizations",
        headers=_headers(owner_token),
        json={"name": f"Page-{uuid4().hex[:6]}"},
    )
    org_id = UUID(org_resp.json()["data"]["id"])

    async with transaction() as session:
        for i in range(59):
            email = f"m-{i:02d}-{uuid4().hex[:6]}@example.com"
            user = await users.create_if_missing(session, email, name=f"Member {i:02d}")
            await orgs_repo.add_membership(session, org_id, user.id, role=Role.MEMBER)

    bad_cursor = await client.get(
        f"/organizations/{org_id}/members",
        headers=_headers(owner_token),
        params={"offset_id": str(uuid4()), "limit": 25},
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
            f"/organizations/{org_id}/members",
            headers=_headers(owner_token),
            params=params,
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        collected.extend(item["user_id"] for item in data["members"])
        pages += 1
        if not data["has_more"]:
            assert data["next_offset_id"] is None
            break
        offset_id = str(data["next_offset_id"])

    assert pages == 3
    assert len(collected) == 60
    assert len(set(collected)) == 60


async def test_updates_and_features_stay_in_their_organization(client: AsyncClient) -> None:
    user_id, _, token = await _make_user_and_token(client)
    org_ids: list[UUID] = []
    update_ids: list[UUID] = []
    for headline in ("Said in the first", "Said in the second"):
        made = await client.post("/organizations", headers=_headers(token), json={"name": headline})
        org_id = UUID(made.json()["data"]["id"])
        async with transaction() as session:
            connection = Connection(organization_id=org_id, user_id=user_id, name="Claude Code")
            session.add(connection)
            await session.flush()
            sent, feature = await updates.send(
                session, connection, feature="Handover", headline=headline
            )
        await search.embed_update(org_id, sent.id)
        org_ids.append(org_id)
        update_ids.append(sent.id)

    first, second = org_ids
    listed = f"/organizations/{first}/updates"
    for params in ({}, {"query": "said"}, {"query": "handover"}):
        found = await client.get(listed, headers=_headers(token), params=params)
        assert [row["headline"] for row in found.json()["data"]["updates"]] == ["Said in the first"]

    question = await search.read_question("Said in the second")
    assert question.vector is not None
    async with transaction() as session:
        by_meaning = await ranked.rank_by_meaning(
            session, first, updates.UpdateFilters(), vector=question.vector, least=0.0, limit=9
        )
        near = await ranked.list_near(session, first, update_ids[0], enough=30, limit=9)
    assert by_meaning == [update_ids[0]]
    assert [row[0].id for row, _, _ in near] == [update_ids[0]]

    by_feature = await client.get(
        listed, headers=_headers(token), params={"feature_id": str(feature.id)}
    )
    assert by_feature.json()["data"]["updates"] == []
    after = await client.get(
        listed, headers=_headers(token), params={"offset_id": str(update_ids[1])}
    )
    assert after.status_code == 404

    for method, path in (("GET", ""), ("GET", "/close"), ("DELETE", "")):
        reached = await client.request(
            method, f"{listed}/{update_ids[1]}{path}", headers=_headers(token)
        )
        assert reached.status_code == 404

    for org_id, update_id, status in ((first, update_ids[1], 404), (first, update_ids[0], 201)):
        started = await client.post(
            f"/organizations/{org_id}/posts",
            headers=_headers(token),
            json={"topic": "From an update", "update_ids": [str(update_id)]},
        )
        assert started.status_code == status
    own = await client.get(f"{listed}/{update_ids[0]}", headers=_headers(token))
    assert [post["topic"] for post in own.json()["data"]["posts"]] == ["From an update"]
    async with transaction() as session:
        using = await posts.list_using(session, second, update_ids)
    assert using == {update_id: [] for update_id in update_ids}

    names = await client.get(f"/organizations/{second}/features", headers=_headers(token))
    assert [row["id"] for row in names.json()["data"]["features"]] == [str(feature.id)]
