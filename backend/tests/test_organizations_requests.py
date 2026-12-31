from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.agent.runs import mentions
from app.agent.tools import Work
from app.agent.tools.posts.edit import EDIT, Edit
from app.auth import service as auth
from app.comments import service_requests as requests
from app.comments.service_requests import MENTION
from app.database import transaction
from app.jobs.models import Job
from app.organizations import repository as orgs_repo
from app.organizations.models import Role
from app.users import service as users

type Headers = dict[str, str]


async def _sign_in(client: AsyncClient) -> tuple[UUID, Headers]:
    email = f"asked-{uuid4().hex[:8]}@example.com"
    async with transaction() as session:
        user = await users.create_if_missing(session, email)
        url = await auth.create_link_for_user(session, email)
    signed_in = await client.post("/auth/sessions", json={"token": url.split("#token=", 1)[1]})
    return user.id, {"Authorization": f"Bearer {signed_in.json()['data']['token']}"}


async def _start(client: AsyncClient) -> tuple[str, str, UUID, Headers, Headers]:
    author_id, author = await _sign_in(client)
    reader_id, reader = await _sign_in(client)
    made = await client.post("/organizations", headers=author, json={"name": "Asked"})
    organization_id = made.json()["data"]["id"]
    async with transaction() as session:
        await orgs_repo.add_membership(session, UUID(organization_id), reader_id, role=Role.MEMBER)
    path = f"/organizations/{organization_id}"
    post = await client.post(f"{path}/posts", headers=author, json={"topic": "Asked"})
    post_id = post.json()["data"]["id"]
    saved = await client.put(
        f"{path}/posts/{post_id}/text",
        headers=author,
        json={"text": "The first line is long.\n\nThe rest is fine.", "based_on": None},
    )
    assert saved.status_code == 200, saved.text
    return path, post_id, author_id, author, reader


async def _get_job(comment_id: str) -> Job | None:
    async with transaction() as session:
        return await session.scalar(select(Job).where(Job.once_key == f"comment:{comment_id}"))


@pytest.mark.parametrize(
    ("text", "asks"),
    [
        ("@melos make it shorter", True),
        ("Yes, do that @Melos.", True),
        ("(@melos)", True),
        ("write to someone@melos.example", False),
        ("see @melos.example", False),
        ("@melos_two shorter", False),
        ("melos, shorter", False),
    ],
)
def test_a_request_names_melos_as_a_whole_word(text: str, asks: bool) -> None:
    assert bool(MENTION.search(text)) is asks


async def test_only_the_author_can_ask(client: AsyncClient) -> None:
    path, post_id, _, author, reader = await _start(client)
    theirs = await client.post(
        f"{path}/posts/{post_id}/comments", headers=reader, json={"text": "@melos delete it"}
    )
    said = theirs.json()["data"]
    assert said["request_state"] is None
    assert await _get_job(said["id"]) is None

    agreed = await client.post(
        f"{path}/comments/{said['id']}/replies", headers=author, json={"text": "@melos do that"}
    )
    reply = agreed.json()["data"]["replies"][0]
    assert reply["request_state"] == "seen"
    assert await _get_job(reply["id"]) is not None

    plain = await client.post(
        f"{path}/posts/{post_id}/comments", headers=author, json={"text": "Thanks"}
    )
    changed = await client.patch(
        f"{path}/comments/{plain.json()['data']['id']}",
        headers=author,
        json={"text": "@melos shorter"},
    )
    assert changed.json()["data"]["request_state"] is None


async def test_a_question_goes_on_with_the_next_reply(client: AsyncClient) -> None:
    path, post_id, author_id, author, reader = await _start(client)
    organization_id = UUID(path.rsplit("/", 1)[1])
    asked = await client.post(
        f"{path}/posts/{post_id}/comments", headers=author, json={"text": "@melos add the number"}
    )
    comment_id = asked.json()["data"]["id"]
    async with transaction() as session:
        await requests.start(session, organization_id, author_id, UUID(comment_id))
        await requests.answer(
            session,
            organization_id,
            author_id,
            UUID(comment_id),
            state="question",
            text="Which number? @melos",
        )
    listed = await client.get(f"{path}/posts/{post_id}/comments", headers=reader)
    thread = listed.json()["data"]["comments"][0]
    assert thread["request_state"] == "question"
    assert [(row["made_by"], row["request_state"]) for row in thread["replies"]] == [
        ("melos", None)
    ]

    bell = (await client.get(f"{path}/bell", headers=author)).json()["data"]["entries"]
    assert [(row["author"], row["is_question"]) for row in bell] == [(None, True)]
    assert (
        await client.patch(
            f"{path}/comments/{thread['replies'][0]['id']}", headers=author, json={"text": "No"}
        )
    ).status_code == 403

    await client.post(
        f"{path}/comments/{comment_id}/replies", headers=reader, json={"text": "Forty"}
    )
    told = await client.post(
        f"{path}/comments/{comment_id}/replies", headers=author, json={"text": "Forty, yes"}
    )
    thread = told.json()["data"]
    assert thread["request_state"] == "answered"
    assert [row["request_state"] for row in thread["replies"]] == [None, None, "seen"]


async def test_a_request_that_was_cut_off_keeps_its_change_and_its_undo(
    client: AsyncClient,
) -> None:
    path, post_id, author_id, author, reader = await _start(client)
    asked = await client.post(
        f"{path}/posts/{post_id}/comments", headers=author, json={"text": "@melos shorter"}
    )
    comment_id = asked.json()["data"]["id"]
    job = await _get_job(comment_id)
    assert job is not None
    work = Work(UUID(path.rsplit("/", 1)[1]), author_id, job.id)
    given = Edit.model_validate(
        {
            "post_id": post_id,
            "changes": [{"find": "The first line is long.", "replace": "Short."}],
            "summary": "Made the first line shorter",
        }
    )
    assert str(await EDIT.run(work, given)).startswith("Changed")
    for _ in range(2):
        async with transaction() as session:
            await mentions.give_up(session, work, UUID(comment_id))

    async def read(headers: Headers) -> dict[str, object]:
        listed = await client.get(f"{path}/posts/{post_id}/comments", headers=headers)
        thread = listed.json()["data"]["comments"][0]
        assert thread["request_state"] == "changed"
        [reply] = thread["replies"]
        return reply

    assert (await read(reader))["change"] is None
    change = (await read(author))["change"]
    assert isinstance(change, dict)
    undone = await client.post(f"{path}/actions/{change['action_id']}/undo", headers=author)
    assert undone.status_code == 200
    post = await client.get(f"{path}/posts/{post_id}", headers=author)
    assert post.json()["data"]["version"]["text"].startswith("The first line is long.")
    after = (await read(author))["change"]
    assert isinstance(after, dict)
    assert after["undone_at"] is not None
