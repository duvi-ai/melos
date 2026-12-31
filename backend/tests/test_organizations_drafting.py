from typing import Any
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient

from app.agent.runs import drafts
from app.agent.tools import Work
from app.agent.tools.posts.edit import EDIT, Edit
from app.agent.tools.posts.write import WRITE, Write
from app.agent.words import checks, edits
from app.agent.words.edits import Change
from app.auth import service as auth
from app.chat.service import actions, chat
from app.database import transaction
from app.errors import AppError
from app.jobs import service as jobs
from app.posts.service import drafts as post_drafts
from app.posts.service import posts, versions
from app.users import service as users

type Headers = dict[str, str]


async def _sign_in(client: AsyncClient) -> tuple[UUID, Headers]:
    email = f"drafting-{uuid4().hex[:8]}@example.com"
    async with transaction() as session:
        user = await users.create_if_missing(session, email)
        url = await auth.create_link_for_user(session, email)
    signed_in = await client.post("/auth/sessions", json={"token": url.split("#token=", 1)[1]})
    return user.id, {"Authorization": f"Bearer {signed_in.json()['data']['token']}"}


async def _make_post(client: AsyncClient, headers: Headers, text: str) -> tuple[UUID, str, UUID]:
    made = await client.post("/organizations", headers=headers, json={"name": "Drafting"})
    organization_id = UUID(made.json()["data"]["id"])
    path = f"/organizations/{organization_id}"
    post = await client.post(f"{path}/posts", headers=headers, json={"topic": "The import"})
    post_id = post.json()["data"]["id"]
    if text:
        await client.put(
            f"{path}/posts/{post_id}/text", headers=headers, json={"text": text, "based_on": None}
        )
    return organization_id, path, UUID(post_id)


async def _last_action(work: Work, kind: str, post_id: UUID) -> UUID:
    async with transaction() as session:
        listed = await chat.list_actions_of_run(
            session, work.organization_id, work.user_id, work.run
        )
    return [action.id for action in listed if action.kind == kind and action.target_id == post_id][
        -1
    ]


def test_edits_find_exact_words_once() -> None:
    text = "It\u2019s Riya. She waited. It said \u201cno\u201d. No one\u00a0called."
    changed = edits.apply(
        text,
        [
            Change(find="It's Riya", replace="It was Riya"),
            Change(find='said "no"', replace="said yes"),
            Change(find="No one called", replace="Somebody called"),
        ],
    )
    assert changed == "It was Riya. She waited. It said yes. Somebody called."

    for changes in (
        [Change(find="It", replace="She")],
        [Change(find="missing", replace="")],
        [Change(find="She waited", replace="a"), Change(find="waited. It", replace="b")],
        [Change(find=text, replace="")],
        [Change(find="She waited", replace="a"), Change(find="missing", replace="b")],
    ):
        with pytest.raises(AppError):
            edits.apply(text, changes)


def test_an_edit_leaves_no_empty_lines_at_the_end() -> None:
    assert edits.apply("One.\n\nTwo.", [Change(find="Two.", replace="")]) == "One."


def test_checks_match_whole_words() -> None:
    assert not checks.check_private("The program ran.", ["Ram"])
    assert checks.check_private("We asked RAM about it.", ["Ram"])
    assert checks.check_banned("It\u2019s a game changer!", ["game changer"])
    assert checks.check_length("a" * 3001)
    assert not checks.check_length("a" * 3000)


async def test_an_edit_can_be_undone_until_the_person_types(client: AsyncClient) -> None:
    user_id, headers = await _sign_in(client)
    organization_id, path, post_id = await _make_post(client, headers, "One two three.")
    work = Work(organization_id, user_id, uuid4())

    async def read() -> dict[str, Any]:
        return (await client.get(f"{path}/posts/{post_id}", headers=headers)).json()["data"]

    for find, replace in (("two", "2"), ("three", "3")):
        await EDIT.run(
            work,
            Edit(
                post_id=post_id,
                changes=[Change(find=find, replace=replace)],
                summary=f"Changed {find}",
            ),
        )
    assert (await read())["version"]["text"] == "One 2 3."

    async with transaction() as session:
        listed = await chat.list_actions_of_run(session, organization_id, user_id, work.run)
    first, second = [action.id for action in listed]
    early = await client.post(f"{path}/actions/{first}/undo", headers=headers)
    assert early.json()["error"]["code"] == "CANNOT_UNDO"
    for action_id, text in ((second, "One 2 three."), (first, "One two three.")):
        undone = await client.post(f"{path}/actions/{action_id}/undo", headers=headers)
        assert undone.json()["data"]["undone_at"]
        assert (await read())["version"]["text"] == text
    again = await client.post(f"{path}/actions/{first}/undo", headers=headers)
    assert again.json()["error"]["code"] == "ALREADY_UNDONE"

    next_work = Work(organization_id, user_id, uuid4())
    await EDIT.run(
        next_work,
        Edit(post_id=post_id, changes=[Change(find="two", replace="2")], summary="Changed two"),
    )
    version = (await read())["version"]
    await client.put(
        f"{path}/posts/{post_id}/text",
        headers=headers,
        json={
            "text": "Mine now.",
            "based_on": {"version_id": version["id"], "updated_at": version["updated_at"]},
        },
    )
    action_id = await _last_action(next_work, "post_changed", post_id)
    late = await client.post(f"{path}/actions/{action_id}/undo", headers=headers)
    assert late.json()["error"]["code"] == "CANNOT_UNDO"

    _, stranger = await _sign_in(client)
    _, other_path, _ = await _make_post(client, stranger, "")
    for reached in (path, other_path):
        refused = await client.post(f"{reached}/actions/{action_id}/undo", headers=stranger)
        assert refused.status_code == 404


async def test_a_refused_edit_is_only_in_history(client: AsyncClient) -> None:
    user_id, headers = await _sign_in(client)
    organization_id, path, post_id = await _make_post(client, headers, "A customer called.")
    await client.patch(path, headers=headers, json={"private_words": ["Acme"]})
    said = await EDIT.run(
        Work(organization_id, user_id, uuid4()),
        Edit(
            post_id=post_id,
            changes=[Change(find="A customer", replace="Acme")],
            summary="Named the customer",
        ),
    )
    assert "private" in str(said)
    opened = (await client.get(f"{path}/posts/{post_id}", headers=headers)).json()["data"]
    assert opened["version"]["text"] == "A customer called."
    history = (await client.get(f"{path}/posts/{post_id}/history", headers=headers)).json()["data"]
    assert history["history"][0]["request"] == "Tried: Named the customer"


async def test_a_question_rings_and_its_answer_starts_the_draft(client: AsyncClient) -> None:
    user_id, headers = await _sign_in(client)
    organization_id, path, _ = await _make_post(client, headers, "")
    work = Work(organization_id, user_id, uuid4())
    await WRITE.run(work, Write(topic="Calls", request="Keep it short"))
    listed = (await client.get(f"{path}/posts", headers=headers)).json()["data"]["posts"]
    post_id = UUID(next(row["id"] for row in listed if row["topic"] == "Calls"))
    assert next(row["is_writing"] for row in listed if row["id"] == str(post_id))
    with pytest.raises(AppError, match="already writing"):
        await WRITE.run(Work(organization_id, user_id, uuid4()), Write(post_id=post_id))

    async with transaction() as session:
        await jobs.delete_waiting_for_member(session, organization_id, user_id)
        assert await post_drafts.ask(
            session, organization_id, user_id, post_id, "What did they hear?", based_on=None
        )
    rung = (await client.get(f"{path}/bell", headers=headers)).json()["data"]["entries"]
    assert [(entry["id"], entry["text"], entry["author"]) for entry in rung] == [
        (str(post_id), "What did they hear?", None)
    ]
    await client.patch(f"{path}/posts/{post_id}", headers=headers, json={"topic": "Moved"})
    moved = (await client.get(f"{path}/bell", headers=headers)).json()["data"]["entries"]
    assert moved[0]["created_at"] == rung[0]["created_at"]
    after = await client.get(f"{path}/bell", headers=headers, params={"offset_id": str(post_id)})
    assert after.json()["data"]["entries"] == []

    answered = await client.post(
        f"{path}/posts/{post_id}/answer", headers=headers, json={"text": "Music."}
    )
    assert answered.json()["data"]["is_writing"]
    twice = await client.post(
        f"{path}/posts/{post_id}/answer", headers=headers, json={"text": "Music."}
    )
    assert twice.status_code == 409
    notes = (await client.get(f"{path}/notes", headers=headers)).json()["data"]
    assert "What did they hear? Music." in str(notes)


async def test_a_draft_never_replaces_what_the_person_typed(client: AsyncClient) -> None:
    user_id, headers = await _sign_in(client)
    organization_id, path, post_id = await _make_post(client, headers, "Before.")
    async with transaction() as session:
        opened = await posts.get(session, organization_id, user_id, post_id)
        seen = versions.see(opened.version)
        assert opened.version is not None
        assert seen is not None
        await versions.save_text(
            session, organization_id, user_id, post_id, "Typed meanwhile.", based_on=seen
        )
    async with transaction() as session:
        saved = await post_drafts.save(
            session,
            organization_id,
            user_id,
            post_id,
            "From Melos.",
            topic="",
            update_ids=[],
            based_on=seen,
            question=None,
            needs_answer=False,
        )
    assert not saved.is_current
    after = (await client.get(f"{path}/posts/{post_id}", headers=headers)).json()["data"]
    assert after["version"]["text"] == "Typed meanwhile."
    history = (await client.get(f"{path}/posts/{post_id}/history", headers=headers)).json()["data"]
    assert history["history"][0]["text"] == "From Melos."


async def test_a_draft_that_never_came_asks(client: AsyncClient) -> None:
    user_id, headers = await _sign_in(client)
    organization_id, path, _ = await _make_post(client, headers, "")
    work = Work(organization_id, user_id, uuid4())
    await WRITE.run(work, Write(topic="Lost"))
    listed = (await client.get(f"{path}/posts", headers=headers)).json()["data"]["posts"]
    post_id = UUID(next(row["id"] for row in listed if row["topic"] == "Lost"))
    async with transaction() as session:
        await drafts.give_up(session, work, post_id)
    opened = (await client.get(f"{path}/posts/{post_id}", headers=headers)).json()["data"]
    assert opened["state"] == "question"
    async with transaction() as session:
        action = await actions.get_last(
            session, organization_id, user_id, kind="post_written", target_id=post_id
        )
    assert action is not None
    assert action.after == {"outcome": "failed"}
