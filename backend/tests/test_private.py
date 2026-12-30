import re
from uuid import UUID, uuid4

from fastapi.routing import APIRoute, iter_route_contexts
from httpx import AsyncClient
from sqlalchemy import func, select

from app.auth import service as auth
from app.database import transaction
from app.main import app
from app.notes.models import Note
from app.organizations import repository as orgs_repo
from app.organizations.models import Role
from app.profiles.models import VoiceSample
from app.users import service as users

THEIR_WORDS = "zebra-in-the-basement"
PRIVATE = ("notes", "voice-samples")


async def _sign_in(client: AsyncClient) -> tuple[UUID, dict[str, str]]:
    email = f"private-{uuid4().hex[:8]}@example.com"
    async with transaction() as session:
        user_id = (await users.create_if_missing(session, email)).id
        url = await auth.create_link_for_user(session, email)
    answer = await client.post("/auth/sessions", json={"token": url.split("#token=", 1)[1]})
    assert answer.status_code == 201
    return user_id, {"Authorization": f"Bearer {answer.json()['data']['token']}"}


async def _organization_with_private_things(
    client: AsyncClient,
) -> tuple[str, UUID, dict[str, str], dict[str, str], dict[Role, dict[str, str]]]:
    _, owner = await _sign_in(client)
    created = await client.post("/organizations", headers=owner, json={"name": "Acme"})
    organization_id = str(created.json()["data"]["id"])

    person_id, person = await _sign_in(client)
    others = {Role.OWNER: owner}
    async with transaction() as session:
        await orgs_repo.add_membership(session, UUID(organization_id), person_id, role=Role.MEMBER)
    for role in (Role.MEMBER, Role.ADMIN):
        user_id, others[role] = await _sign_in(client)
        async with transaction() as session:
            await orgs_repo.add_membership(session, UUID(organization_id), user_id, role=role)

    ids: dict[str, str] = {}
    for kind in PRIVATE:
        saved = await client.post(
            f"/organizations/{organization_id}/{kind}", headers=person, json={"text": THEIR_WORDS}
        )
        assert saved.status_code == 201
        ids[kind] = str(saved.json()["data"]["id"])
    return organization_id, person_id, person, ids, others


async def test_nobody_else_reaches_notes_or_voice_samples(client: AsyncClient) -> None:
    organization_id, person_id, person, ids, others = await _organization_with_private_things(
        client
    )
    known = {
        "organization_id": organization_id,
        "user_id": str(person_id),
        "note_id": ids["notes"],
        "sample_id": ids["voice-samples"],
    }
    paths = [
        re.sub(r"\{([a-z_]+)\}", lambda found: known.get(found[1], str(uuid4())), ctx.route.path)
        for ctx in iter_route_contexts(app.routes)
        if isinstance(ctx.route, APIRoute)
        and "GET" in (ctx.route.methods or ())
        and "{organization_id}" in ctx.route.path
        and not ctx.route.path.endswith("/events")
    ]
    assert len(paths) >= 10

    for headers in others.values():
        for path in paths:
            for query in ({}, {"query": THEIR_WORDS}):
                assert (
                    THEIR_WORDS not in (await client.get(path, headers=headers, params=query)).text
                )
        for kind, row_id in ids.items():
            path = f"/organizations/{organization_id}/{kind}/{row_id}"
            changed = await client.patch(path, headers=headers, json={"text": "Changed"})
            assert changed.status_code == 404
            assert (await client.delete(path, headers=headers)).status_code == 404

    for kind in PRIVATE:
        mine = await client.get(f"/organizations/{organization_id}/{kind}", headers=person)
        assert [row["text"] for row in mine.json()["data"][kind.replace("-", "_")]] == [THEIR_WORDS]


async def test_notes_and_voice_samples_are_gone_when_the_person_leaves(
    client: AsyncClient,
) -> None:
    organization_id, person_id, person, _, _ = await _organization_with_private_things(client)

    left = await client.delete(
        f"/organizations/{organization_id}/members/{person_id}", headers=person
    )
    assert left.status_code == 204

    async with transaction() as session:
        for table in (Note, VoiceSample):
            kept = await session.scalar(
                select(func.count()).select_from(table).where(table.user_id == person_id)
            )
            assert kept == 0
