from uuid import UUID, uuid4

from httpx import AsyncClient

from app.auth import service as auth
from app.database import transaction
from app.posts import service as posts
from app.posts import service_search as ranked
from app.search import service as search
from app.users import service as users


async def _sign_in(client: AsyncClient) -> dict[str, str]:
    email = f"posts-{uuid4().hex[:8]}@example.com"
    async with transaction() as session:
        await users.create_if_missing(session, email)
        url = await auth.create_link_for_user(session, email)
    signed_in = await client.post("/auth/sessions", json={"token": url.split("#token=", 1)[1]})
    return {"Authorization": f"Bearer {signed_in.json()['data']['token']}"}


async def test_posts_and_comments_stay_in_their_organization(client: AsyncClient) -> None:
    headers = await _sign_in(client)
    organization_ids: list[UUID] = []
    post_ids: list[str] = []
    version_ids: list[str] = []
    comment_ids: list[str] = []
    for name in ("Said in the first", "Said in the second"):
        made = await client.post("/organizations", headers=headers, json={"name": name})
        organization_id = UUID(made.json()["data"]["id"])
        listed = f"/organizations/{organization_id}/posts"
        post = await client.post(listed, headers=headers, json={"topic": name})
        post_id = post.json()["data"]["id"]
        saved = await client.put(
            f"{listed}/{post_id}/text", headers=headers, json={"text": name, "based_on": None}
        )
        comment = await client.post(
            f"{listed}/{post_id}/comments", headers=headers, json={"text": name}
        )
        await search.embed_post(organization_id, UUID(post_id))
        organization_ids.append(organization_id)
        post_ids.append(post_id)
        version_ids.append(saved.json()["data"]["version"]["id"])
        comment_ids.append(comment.json()["data"]["id"])

    first = f"/organizations/{organization_ids[0]}"
    for params in ({}, {"query": "said"}):
        found = await client.get(f"{first}/posts", headers=headers, params=params)
        assert [row["id"] for row in found.json()["data"]["posts"]] == [post_ids[0]]

    question = await search.read_question("Said in the second")
    assert question.vector is not None
    async with transaction() as session:
        by_meaning = await ranked.rank_by_meaning(
            session,
            organization_ids[0],
            posts.PostFilters(),
            vector=question.vector,
            least=0.0,
            limit=9,
        )
    assert by_meaning == [UUID(post_ids[0])]

    other_post = f"{first}/posts/{post_ids[1]}"
    other_comment = f"{first}/comments/{comment_ids[1]}"
    seen = {"text": "Mine now", "based_on": None}
    for method, path, body in (
        ("GET", other_post, None),
        ("PATCH", other_post, {"topic": "Mine now"}),
        ("DELETE", other_post, None),
        ("PUT", f"{other_post}/text", seen),
        ("POST", f"{other_post}/copied", None),
        ("POST", f"{other_post}/posted", None),
        ("POST", f"{other_post}/not-posted", None),
        ("POST", f"{other_post}/recover", None),
        ("GET", f"{other_post}/history", None),
        ("GET", f"{other_post}/comments", None),
        ("POST", f"{other_post}/comments", {"text": "Hello"}),
        ("POST", f"{first}/posts/{post_ids[0]}/versions/{version_ids[1]}/restore", None),
        ("POST", f"{other_comment}/replies", {"text": "Hello"}),
        ("PATCH", other_comment, {"text": "Mine now"}),
        ("PUT", f"{other_comment}/reactions/heart", None),
        ("DELETE", f"{other_comment}/reactions/heart", None),
        ("POST", f"{other_comment}/done", None),
        ("POST", f"{other_comment}/reopen", None),
        ("DELETE", other_comment, None),
    ):
        reached = await client.request(method, path, headers=headers, json=body)
        assert reached.status_code == 404, f"{method} {path} returned {reached.status_code}"

    after = await client.get(f"{first}/posts", headers=headers, params={"offset_id": post_ids[1]})
    assert after.status_code == 404
