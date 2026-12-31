import asyncio
import re
from uuid import UUID, uuid4

from fastapi.routing import APIRoute, iter_route_contexts
from httpx import AsyncClient
from sqlalchemy import func, select

from app.agent.page import context
from app.agent.runs import mentions
from app.agent.tools import Unheard, Work, use
from app.agent.tools.reading.look_up import LOOK_UP, LookUp
from app.auth import service as auth
from app.chat.models import AgentAction, Message
from app.chat.schemas import Call, Source, Step
from app.chat.service import chat
from app.chat.service.writing import Writing
from app.clients.model import ToolCall
from app.database import transaction
from app.main import app
from app.notes import service as notes
from app.notes.models import Note
from app.organizations import repository as orgs_repo
from app.organizations import service as orgs
from app.organizations.models import Role
from app.profiles.models import VoiceSample
from app.users import service as users

THEIR_WORDS = "zebra-in-the-basement"
PRIVATE = ("notes", "voice-samples")
FOUND = Call(
    name="search_web",
    arguments={},
    result=THEIR_WORDS,
    sources=[Source(url="https://example.com/a", title=THEIR_WORDS)],
    suggestions=f"<p>{THEIR_WORDS}</p>",
)
REPLY = f"I kept {THEIR_WORDS} in mind"


async def _sign_in(client: AsyncClient) -> tuple[UUID, dict[str, str]]:
    email = f"private-{uuid4().hex[:8]}@example.com"
    async with transaction() as session:
        user_id = (await users.create_if_missing(session, email)).id
        url = await auth.create_link_for_user(session, email)
    answer = await client.post("/auth/sessions", json={"token": url.split("#token=", 1)[1]})
    assert answer.status_code == 201
    return user_id, {"Authorization": f"Bearer {answer.json()['data']['token']}"}


async def _chat(
    client: AsyncClient, organization_id: str, person_id: UUID, person: dict[str, str]
) -> str:
    path = f"/organizations/{organization_id}/messages"
    sent = await client.post(path, headers=person, json={"text": THEIR_WORDS})
    assert sent.status_code == 201
    message_id = UUID(sent.json()["data"]["id"])
    owner = UUID(organization_id), person_id
    async with transaction() as session:
        note = await notes.add_note(session, *owner, THEIR_WORDS)
        await chat.add_action(
            session,
            *owner,
            key=f"{message_id}:",
            kind="note_added",
            target_id=note.id,
            after={"text": THEIR_WORDS},
        )
        reply = await chat.save_reply(
            session,
            *owner,
            answers=[message_id],
            text=REPLY,
            steps=[Step(text="", calls=[FOUND])],
            run=f"{message_id}:",
        )
        await orgs.save_chat_summary(
            session, *owner, summary=THEIR_WORDS, until=reply.id, replaces=None
        )
    writing = Writing(*owner, message_id)
    await writing.start()
    await writing.add(THEIR_WORDS)
    await writing.send_rest()
    return str(message_id)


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
    ids["messages"] = await _chat(client, organization_id, person_id, person)
    return organization_id, person_id, person, ids, others


async def test_nobody_else_reaches_notes_voice_samples_or_chat(client: AsyncClient) -> None:
    organization_id, person_id, person, ids, others = await _organization_with_private_things(
        client
    )
    known = {
        "organization_id": organization_id,
        "user_id": str(person_id),
        "note_id": ids["notes"],
        "sample_id": ids["voice-samples"],
        "message_id": ids["messages"],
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
        retried = await client.post(
            f"/organizations/{organization_id}/messages/{ids['messages']}/retry", headers=headers
        )
        assert retried.status_code == 404
        for kind in PRIVATE:
            row_id = ids[kind]
            path = f"/organizations/{organization_id}/{kind}/{row_id}"
            changed = await client.patch(path, headers=headers, json={"text": "Changed"})
            assert changed.status_code == 404
            assert (await client.delete(path, headers=headers)).status_code == 404

    for kind in PRIVATE:
        mine = await client.get(f"/organizations/{organization_id}/{kind}", headers=person)
        texts = {row["text"] for row in mine.json()["data"][kind.replace("-", "_")]}
        assert texts == {THEIR_WORDS}

    path = f"/organizations/{organization_id}/messages"
    said = (await client.get(path, headers=person)).json()["data"]["messages"]
    assert [row["text"] for row in said] == [REPLY, THEIR_WORDS]
    assert said[0]["actions"][0]["after"] == {"text": THEIR_WORDS}
    assert said[1]["reply_id"] == said[0]["id"]
    assert "steps" not in said[0]
    assert said[0]["sources"] == [{"url": "https://example.com/a", "title": THEIR_WORDS}]
    assert said[0]["suggestions"] == [FOUND.suggestions]
    now = (await client.get(f"{path}/writing", headers=person)).json()["data"]["writing"]
    assert now["text"] == THEIR_WORDS


async def test_a_message_sent_twice_is_there_once(client: AsyncClient) -> None:
    organization_id, _, person, _, others = await _organization_with_private_things(client)
    path = f"/organizations/{organization_id}/messages"
    message = {"text": "Only once", "send_key": str(uuid4())}

    async def send(headers: dict[str, str]) -> str:
        answer = await client.post(path, headers=headers, json=message)
        assert answer.status_code == 201
        return str(answer.json()["data"]["id"])

    assert len(set(await asyncio.gather(*(send(person) for _ in range(4))))) == 1
    said = (await client.get(path, headers=person)).json()["data"]["messages"]
    assert [row["text"] for row in said].count("Only once") == 1

    ids = [await send(headers) for headers in (person, *others.values())]
    assert len(set(ids)) == len(ids)


async def test_the_agent_finds_only_the_chat_of_the_person_it_works_for(
    client: AsyncClient,
) -> None:
    organization_id, person_id, _, _, others = await _organization_with_private_things(client)
    async with transaction() as session:
        members, _, _ = await orgs.list_members(
            session, UUID(organization_id), query=None, team_id=None, offset_id=None, limit=100
        )
        theirs = next(user for _, user in members if user.id == person_id)
    assert len(members) == len(others) + 1

    async def look(user_id: UUID, **given: str) -> str:
        work = Work(UUID(organization_id), user_id, uuid4())
        return str(await LOOK_UP.run(work, LookUp.model_validate({"what": "chat", **given})))

    for _, user in members:
        asks = [
            {},
            {"query": THEIR_WORDS},
            {"person": theirs.email},
            {"query": THEIR_WORDS, "person": theirs.email, "since": "2026-01-01"},
        ]
        for given in asks:
            found = await look(user.id, **given)
            assert (THEIR_WORDS in found) is (user.id == person_id)
        for what in ("samples", "people", "launches"):
            is_theirs = what == "samples" and user.id == person_id
            found = await look(user.id, what=what, person=theirs.email)
            assert (THEIR_WORDS in found) is is_theirs


async def test_nothing_private_goes_into_an_answer_everyone_reads(client: AsyncClient) -> None:
    organization_id, person_id, _, _, _ = await _organization_with_private_things(client)
    work = Work(UUID(organization_id), person_id, uuid4())
    for what in ("chat", "samples"):
        call = ToolCall("1", LOOK_UP.name, {"what": what})
        told = await use(mentions.TOOLS, work, call, Unheard(), [], most_bytes=4000)
        assert THEIR_WORDS not in told.text


async def test_the_agent_sees_only_what_is_theirs(client: AsyncClient) -> None:
    organization_id, person_id, person, _, others = await _organization_with_private_things(client)
    path = f"/organizations/{organization_id}/messages"
    for headers in (person, *others.values()):
        assert (await client.post(path, headers=headers, json={"text": "Hi"})).status_code == 201

    async with transaction() as session:
        members, _, _ = await orgs.list_members(
            session, UUID(organization_id), query=None, team_id=None, offset_id=None, limit=100
        )
        for _, user in members:
            work = Work(UUID(organization_id), user.id, uuid4())
            waiting = await chat.list_waiting(session, work.organization_id, user.id)
            page = await context.build(session, work, waiting, room=100_000, tools_tokens=0)
            assert (THEIR_WORDS in str(page.messages)) is (user.id == person_id)


async def test_everything_private_is_gone_when_the_person_leaves(
    client: AsyncClient,
) -> None:
    organization_id, person_id, person, _, _ = await _organization_with_private_things(client)

    left = await client.delete(
        f"/organizations/{organization_id}/members/{person_id}", headers=person
    )
    assert left.status_code == 204

    async with transaction() as session:
        for table in (Note, VoiceSample, Message, AgentAction):
            kept = await session.scalar(
                select(func.count()).select_from(table).where(table.user_id == person_id)
            )
            assert kept == 0
