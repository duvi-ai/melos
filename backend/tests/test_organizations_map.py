from uuid import UUID, uuid4

from httpx import AsyncClient

from app.auth import service as auth
from app.database import transaction
from app.oauth.models import Connection
from app.search import service as search
from app.updates import service as updates
from app.users import service as users


async def test_the_map_names_only_what_it_shows(client: AsyncClient) -> None:
    email = f"map-{uuid4().hex[:8]}@example.com"
    async with transaction() as session:
        user = await users.create_if_missing(session, email)
        url = await auth.create_link_for_user(session, email)
    signed_in = await client.post("/auth/sessions", json={"token": url.split("#token=", 1)[1]})
    headers = {"Authorization": f"Bearer {signed_in.json()['data']['token']}"}
    made = await client.post("/organizations", headers=headers, json={"name": "Map"})
    org_id = UUID(made.json()["data"]["id"])
    async with transaction() as session:
        connection = Connection(organization_id=org_id, user_id=user.id, name="Claude Code")
        session.add(connection)
        await session.flush()
        sent = [
            (await updates.send(session, connection, feature="Imports", headline=headline))[0].id
            for headline in (
                "Spreadsheet imports pick up where they stopped",
                "Spreadsheet imports name the row that failed",
                "Large spreadsheet imports run in the background",
                "Spreadsheet imports read old files",
                "Spreadsheet imports match the columns",
                "Spreadsheet imports take one step",
            )
        ]
    for update_id in sent:
        await search.embed_update(org_id, update_id)

    opened = await client.get(f"/organizations/{org_id}/updates/{sent[0]}/close", headers=headers)
    close = opened.json()["data"]["close"]
    around = [near["update"]["id"] for near in close]
    further = [row["id"] for near in close for row in near["further"]]
    assert len(around) == 3
    assert all(set(near["linked"]) <= set(around) - {near["update"]["id"]} for near in close)
    assert any(near["linked"] for near in close)
    assert further
    assert len({str(sent[0]), *around, *further}) == 1 + len(around) + len(further)
