import asyncio
from datetime import timedelta
from uuid import UUID, uuid4

from httpx import AsyncClient
from sqlalchemy import func, select, update

from app.auth import service as auth
from app.auth.models import LoginLink, UserSession
from app.database import AsyncSession, transaction
from app.jobs.models import Job
from app.users import service as users


async def _new_person_link(session: AsyncSession, email: str) -> str:
    user = await users.create_if_missing(session, email)
    return await auth.create_link_for_user(session, user.email)


async def _fresh_email() -> str:
    return f"person-{uuid4().hex[:8]}@example.com"


async def test_a_link_works_once_and_second_use_is_link_expired(client: AsyncClient) -> None:
    email = await _fresh_email()
    async with transaction() as session:
        url = await _new_person_link(session, email)
    token = url.split("#token=", 1)[1]

    first = await client.post("/auth/sessions", json={"token": token})
    assert first.status_code == 201
    session_token = first.json()["data"]["token"]
    assert session_token
    assert first.json()["data"]["user"]["email"] == email

    second = await client.post("/auth/sessions", json={"token": token})
    assert second.status_code == 410
    assert second.json()["error"]["code"] == "LINK_EXPIRED"


async def test_a_link_older_than_15_minutes_does_not_work(client: AsyncClient) -> None:
    email = await _fresh_email()
    async with transaction() as session:
        url = await _new_person_link(session, email)
    token = url.split("#token=", 1)[1]

    async with transaction() as session:
        await session.execute(
            update(LoginLink)
            .where(LoginLink.email == email)
            .values(expires_at=func.now() - timedelta(seconds=1))
        )

    response = await client.post("/auth/sessions", json={"token": token})
    assert response.status_code == 410
    assert response.json()["error"]["code"] == "LINK_EXPIRED"


async def test_two_requests_with_one_link_at_once_create_one_session(
    client: AsyncClient,
) -> None:
    email = await _fresh_email()
    async with transaction() as session:
        url = await _new_person_link(session, email)
    token = url.split("#token=", 1)[1]

    responses = await asyncio.gather(
        client.post("/auth/sessions", json={"token": token}),
        client.post("/auth/sessions", json={"token": token}),
    )
    statuses = sorted(response.status_code for response in responses)
    assert statuses == [201, 410]


async def test_known_and_unknown_addresses_get_the_same_answer_and_rate_limit(
    client: AsyncClient,
) -> None:
    known = await _fresh_email()
    unknown = await _fresh_email()
    async with transaction() as session:
        await users.create_if_missing(session, known)

    known_response = await client.post("/auth/links", json={"email": known})
    unknown_response = await client.post("/auth/links", json={"email": unknown})

    assert known_response.status_code == 204
    assert unknown_response.status_code == 204
    assert known_response.content == b""
    assert unknown_response.content == b""

    async with transaction() as session:
        known_jobs = await session.execute(
            select(func.count())
            .select_from(Job)
            .join(LoginLink, LoginLink.id == Job.payload["link_id"].astext.cast(LoginLink.id.type))
            .where(Job.kind == auth.MAIL_SIGN_IN_KIND, LoginLink.email == known)
        )
        unknown_jobs = await session.execute(
            select(func.count())
            .select_from(Job)
            .join(LoginLink, LoginLink.id == Job.payload["link_id"].astext.cast(LoginLink.id.type))
            .where(Job.kind == auth.MAIL_SIGN_IN_KIND, LoginLink.email == unknown)
        )
        assert known_jobs.scalar_one() == 1
        assert unknown_jobs.scalar_one() == 1

    for _ in range(4):
        resp = await client.post("/auth/links", json={"email": unknown})
        assert resp.status_code == 204

    limited = await client.post("/auth/links", json={"email": unknown})
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "TOO_MANY_LINKS"


async def test_signed_out_or_expired_session_is_401(client: AsyncClient) -> None:
    email = await _fresh_email()
    async with transaction() as session:
        url = await _new_person_link(session, email)
    token = url.split("#token=", 1)[1]

    created = await client.post("/auth/sessions", json={"token": token})
    session_token = created.json()["data"]["token"]
    headers = {"Authorization": f"Bearer {session_token}"}

    me = await client.get("/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["data"]["email"] == email

    updated = await client.patch("/me", headers=headers, json={"name": "Riya", "time_zone": "UTC"})
    assert updated.status_code == 200
    assert updated.json()["data"]["name"] == "Riya"

    bad_tz = await client.patch("/me", headers=headers, json={"time_zone": "Mars/Olympus"})
    assert bad_tz.status_code == 422

    sign_out = await client.delete("/auth/sessions/current", headers=headers)
    assert sign_out.status_code == 204
    assert (await client.get("/me", headers=headers)).status_code == 401

    async with transaction() as session:
        url2 = await _new_person_link(session, email)
    created2 = await client.post("/auth/sessions", json={"token": url2.split("#token=", 1)[1]})
    token2 = created2.json()["data"]["token"]
    async with transaction() as session:
        await session.execute(
            update(UserSession)
            .where(UserSession.token_hash == auth.hash_token(token2))
            .values(expires_at=func.now() - timedelta(seconds=1))
        )
    expired = await client.get("/me", headers={"Authorization": f"Bearer {token2}"})
    assert expired.status_code == 401
    assert expired.json()["error"]["code"] == "UNAUTHORIZED"


async def test_raw_tokens_are_never_stored_in_the_database(client: AsyncClient) -> None:
    email = f"Ri.Ya+{uuid4().hex[:6]}@Example.com"
    normalized = email.lower()
    async with transaction() as session:
        url = await _new_person_link(session, email)
    assert "/sign-in/link#token=" in url
    link_token = url.split("#token=", 1)[1]

    response = await client.post("/auth/sessions", json={"token": link_token})
    assert response.status_code == 201
    session_token = response.json()["data"]["token"]
    assert response.json()["data"]["user"]["email"] == normalized

    async with transaction() as session:
        links = list((await session.execute(select(LoginLink))).scalars().all())
        sessions = list((await session.execute(select(UserSession))).scalars().all())
        queued = list((await session.execute(select(Job))).scalars().all())

    assert links
    assert all(link.token_hash != link_token for link in links)
    assert sessions
    assert all(row.token_hash != session_token for row in sessions)
    assert all(
        link_token not in str(job.payload) and session_token not in str(job.payload)
        for job in queued
    )


async def test_prepare_link_email_skips_unknown_and_rotates_on_retry() -> None:
    known = await _fresh_email()
    unknown = await _fresh_email()
    async with transaction() as session:
        await users.create_if_missing(session, known)
        await auth.request_link(session, known)
        await auth.request_link(session, unknown)
        known_link = (
            await session.execute(select(LoginLink).where(LoginLink.email == known))
        ).scalar_one()
        unknown_link = (
            await session.execute(select(LoginLink).where(LoginLink.email == unknown))
        ).scalar_one()

    async with transaction() as session:
        assert await auth.prepare_link_email(session, unknown_link.id) is None
        first = await auth.prepare_link_email(session, known_link.id)
        second = await auth.prepare_link_email(session, known_link.id)

    assert first is not None
    assert second is not None
    assert first[1] != second[1]
    assert isinstance(known_link.id, UUID)


async def test_last_used_at_updates_at_most_once_per_hour(client: AsyncClient) -> None:
    email = await _fresh_email()
    async with transaction() as session:
        url = await _new_person_link(session, email)
    created = await client.post("/auth/sessions", json={"token": url.split("#token=", 1)[1]})
    session_token = created.json()["data"]["token"]
    token_hash = auth.hash_token(session_token)
    headers = {"Authorization": f"Bearer {session_token}"}

    assert (await client.get("/me", headers=headers)).status_code == 200
    async with transaction() as session:
        first_seen = (
            await session.execute(
                select(UserSession.last_used_at).where(UserSession.token_hash == token_hash)
            )
        ).scalar_one()
    assert first_seen is not None

    await asyncio.sleep(0.05)
    assert (await client.get("/me", headers=headers)).status_code == 200
    async with transaction() as session:
        second_seen = (
            await session.execute(
                select(UserSession.last_used_at).where(UserSession.token_hash == token_hash)
            )
        ).scalar_one()
    assert second_seen == first_seen

    async with transaction() as session:
        await session.execute(
            update(UserSession)
            .where(UserSession.token_hash == token_hash)
            .values(last_used_at=func.now() - timedelta(hours=2))
        )
    assert (await client.get("/me", headers=headers)).status_code == 200
    async with transaction() as session:
        refreshed = (
            await session.execute(
                select(UserSession.last_used_at).where(UserSession.token_hash == token_hash)
            )
        ).scalar_one()
    assert refreshed is not None
    assert refreshed > first_seen


async def test_cleaning_keeps_what_still_works(client: AsyncClient) -> None:
    kept, old = await _fresh_email(), await _fresh_email()
    tokens = {}
    for email in (kept, old):
        async with transaction() as session:
            url = await _new_person_link(session, email)
        created = await client.post("/auth/sessions", json={"token": url.split("#token=", 1)[1]})
        tokens[email] = auth.hash_token(created.json()["data"]["token"])

    async with transaction() as session:
        await session.execute(
            update(LoginLink)
            .where(LoginLink.email == old)
            .values(created_at=func.now() - timedelta(days=2))
        )
        await session.execute(
            update(UserSession)
            .where(UserSession.token_hash == tokens[old])
            .values(expires_at=func.now() - timedelta(seconds=1))
        )
        await auth.clean(session)

    async with transaction() as session:
        links = await session.scalars(
            select(LoginLink.email).where(LoginLink.email.in_([kept, old]))
        )
        sessions = await session.scalars(
            select(UserSession.token_hash).where(UserSession.token_hash.in_(tokens.values()))
        )
        assert links.all() == [kept]
        assert sessions.all() == [tokens[kept]]


async def test_malformed_emails_are_rejected_and_burst_limit_holds(client: AsyncClient) -> None:
    for bad in ("a@b.", "a@.b", "a@b..c", "no-at.example.com"):
        resp = await client.post("/auth/links", json={"email": bad})
        assert resp.status_code == 422
        assert resp.json()["error"]["code"] == "VALIDATION_FAILED"

    email = await _fresh_email()
    for _ in range(4):
        assert (await client.post("/auth/links", json={"email": email})).status_code == 204

    burst = await asyncio.gather(
        client.post("/auth/links", json={"email": email}),
        client.post("/auth/links", json={"email": email}),
    )
    assert sorted(resp.status_code for resp in burst) == [204, 429]


async def test_many_people_back_after_an_hour_are_all_let_in(client: AsyncClient) -> None:
    tokens = []
    for _ in range(25):
        async with transaction() as session:
            url = await _new_person_link(session, await _fresh_email())
        created = await client.post("/auth/sessions", json={"token": url.split("#token=", 1)[1]})
        tokens.append(created.json()["data"]["token"])

    async def visit_all() -> list[int]:
        answers = await asyncio.gather(
            *(client.get("/me", headers={"Authorization": f"Bearer {token}"}) for token in tokens)
        )
        return [answer.status_code for answer in answers]

    await visit_all()
    async with transaction() as session:
        await session.execute(
            update(UserSession).values(last_used_at=func.now() - timedelta(hours=2))
        )

    async with asyncio.timeout(10):
        assert await visit_all() == [200] * 25
