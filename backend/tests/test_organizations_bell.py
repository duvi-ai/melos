from uuid import UUID, uuid4

from httpx import AsyncClient

from app.auth import service as auth
from app.database import transaction
from app.organizations import repository as orgs_repo
from app.organizations.models import Role
from app.users import service as users


async def _sign_in(client: AsyncClient) -> tuple[UUID, dict[str, str]]:
    email = f"bell-{uuid4().hex[:8]}@example.com"
    async with transaction() as session:
        user = await users.create_if_missing(session, email)
        url = await auth.create_link_for_user(session, email)
    signed_in = await client.post("/auth/sessions", json={"token": url.split("#token=", 1)[1]})
    return user.id, {"Authorization": f"Bearer {signed_in.json()['data']['token']}"}


async def test_the_bell_stays_in_its_organization(client: AsyncClient) -> None:
    _, author = await _sign_in(client)
    reader_id, reader = await _sign_in(client)
    _, stranger = await _sign_in(client)
    paths: list[str] = []
    comment_ids: list[str] = []
    for name in ("Rings in the first", "Rings in the second"):
        made = await client.post("/organizations", headers=author, json={"name": name})
        organization_id = UUID(made.json()["data"]["id"])
        async with transaction() as session:
            await orgs_repo.add_membership(session, organization_id, reader_id, role=Role.MEMBER)
        path = f"/organizations/{organization_id}"
        post = await client.post(f"{path}/posts", headers=author, json={"topic": name})
        comment = await client.post(
            f"{path}/posts/{post.json()['data']['id']}/comments",
            headers=reader,
            json={"text": name},
        )
        paths.append(path)
        comment_ids.append(comment.json()["data"]["id"])

    for path, comment_id in zip(paths, comment_ids, strict=True):
        rung = (await client.get(f"{path}/bell", headers=author)).json()["data"]
        assert [entry["id"] for entry in rung["entries"]] == [comment_id]
        quiet = (await client.get(f"{path}/bell", headers=reader)).json()["data"]
        assert quiet["entries"] == []

    await client.post(f"{paths[0]}/bell/opened", headers=author)
    opened = [
        (await client.get(f"{path}/bell", headers=author)).json()["data"]["opened_at"]
        for path in paths
    ]
    assert opened[0] is not None
    assert opened[1] is None

    after = await client.get(
        f"{paths[0]}/bell", headers=author, params={"offset_id": comment_ids[1]}
    )
    assert after.status_code == 404
    for method, path in (("GET", f"{paths[0]}/bell"), ("POST", f"{paths[0]}/bell/opened")):
        assert (await client.request(method, path, headers=stranger)).status_code == 404
