from datetime import timedelta
from uuid import UUID, uuid4

from httpx import AsyncClient
from sqlalchemy import func, select, update

from app.auth import service as auth
from app.database import transaction
from app.jobs import service as jobs
from app.jobs.models import Job
from app.organizations import service_invites as invites
from app.organizations.models import Invite
from app.users import service as users


async def _make_user_and_token(client: AsyncClient) -> tuple[UUID, str, str]:
    email = f"inv-{uuid4().hex[:8]}@example.com"
    async with transaction() as session:
        user = await users.create_if_missing(session, email)
        url = await auth.create_link_for_user(session, email)
        user_id = user.id
    resp = await client.post("/auth/sessions", json={"token": url.split("#token=", 1)[1]})
    assert resp.status_code == 201
    return user_id, email, str(resp.json()["data"]["token"])


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def test_invite_once_expiry_and_signs_in_invited_address(client: AsyncClient) -> None:
    _, _, owner_token = await _make_user_and_token(client)
    _, other_email, other_token = await _make_user_and_token(client)

    org_resp = await client.post(
        "/organizations",
        headers=_headers(owner_token),
        json={"name": f"Inv-{uuid4().hex[:6]}"},
    )
    org_id = UUID(org_resp.json()["data"]["id"])
    invited_email = f"kabir-{uuid4().hex[:6]}@example.com"

    created = await client.post(
        f"/organizations/{org_id}/invites",
        headers=_headers(owner_token),
        json={"email": invited_email, "role": "lead"},
    )
    assert created.status_code == 201
    invite_id = UUID(created.json()["data"]["id"])

    async with transaction() as session:
        prepared = await invites.prepare_invite_email(session, org_id, invite_id)
    assert prepared is not None
    token = prepared[1].split("#token=", 1)[1]

    look = await client.post("/invites/look", json={"token": token})
    assert look.status_code == 200
    assert look.json()["data"]["email"] == invited_email
    assert look.json()["data"]["role"] == "lead"

    accepted = await client.post(
        "/invites/accept",
        headers=_headers(other_token),
        json={"token": token},
    )
    assert accepted.status_code == 201
    assert accepted.json()["data"]["user"]["email"] == invited_email
    assert accepted.json()["data"]["user"]["email"] != other_email

    second = await client.post("/invites/accept", json={"token": token})
    assert second.status_code == 410
    assert second.json()["error"]["code"] == "LINK_EXPIRED"

    expired_email = f"old-{uuid4().hex[:6]}@example.com"
    expired_created = await client.post(
        f"/organizations/{org_id}/invites",
        headers=_headers(owner_token),
        json={"email": expired_email, "role": "member"},
    )
    expired_id = UUID(expired_created.json()["data"]["id"])
    async with transaction() as session:
        expired_prepared = await invites.prepare_invite_email(session, org_id, expired_id)
        await session.execute(
            update(Invite)
            .where(Invite.id == expired_id)
            .values(expires_at=func.now() - timedelta(seconds=1))
        )
    assert expired_prepared is not None
    expired_token = expired_prepared[1].split("#token=", 1)[1]
    expired_resp = await client.post("/invites/accept", json={"token": expired_token})
    assert expired_resp.status_code == 410
    assert expired_resp.json()["error"]["code"] == "LINK_EXPIRED"


async def test_resending_an_invite_replaces_token_and_keeps_one_row(client: AsyncClient) -> None:
    _, _, owner_token = await _make_user_and_token(client)
    org_resp = await client.post(
        "/organizations",
        headers=_headers(owner_token),
        json={"name": f"Resend-{uuid4().hex[:6]}"},
    )
    org_id = UUID(org_resp.json()["data"]["id"])
    email = f"twice-{uuid4().hex[:6]}@example.com"

    first = await client.post(
        f"/organizations/{org_id}/invites",
        headers=_headers(owner_token),
        json={"email": email, "role": "member"},
    )
    first_id = UUID(first.json()["data"]["id"])
    async with transaction() as session:
        prepared1 = await invites.prepare_invite_email(session, org_id, first_id)
    assert prepared1 is not None
    token1 = prepared1[1].split("#token=", 1)[1]

    second = await client.post(
        f"/organizations/{org_id}/invites",
        headers=_headers(owner_token),
        json={"email": email, "role": "lead"},
    )
    assert second.status_code == 201
    assert second.json()["data"]["id"] == str(first_id)
    assert second.json()["data"]["role"] == "lead"

    async with transaction() as session:
        count = (
            await session.execute(
                select(func.count())
                .select_from(Invite)
                .where(Invite.organization_id == org_id, Invite.email == email)
            )
        ).scalar_one()
        prepared2 = await invites.prepare_invite_email(session, org_id, first_id)
    assert count == 1
    assert prepared2 is not None
    token2 = prepared2[1].split("#token=", 1)[1]
    assert token1 != token2
    assert (await client.post("/invites/accept", json={"token": token1})).status_code == 410
    assert (await client.post("/invites/accept", json={"token": token2})).status_code == 201


async def test_admin_cannot_invite_admin_or_owner_and_existing_member_is_409(
    client: AsyncClient,
) -> None:
    _, owner_email, owner_token = await _make_user_and_token(client)
    admin_id, _, admin_token = await _make_user_and_token(client)

    org_resp = await client.post(
        "/organizations",
        headers=_headers(owner_token),
        json={"name": f"AdminInv-{uuid4().hex[:6]}"},
    )
    org_id = UUID(org_resp.json()["data"]["id"])

    invite = await client.post(
        f"/organizations/{org_id}/invites",
        headers=_headers(owner_token),
        json={"email": f"pre-{uuid4().hex[:6]}@example.com", "role": "member"},
    )
    assert invite.status_code == 201

    from app.organizations import repository as orgs_repo
    from app.organizations.models import Role

    async with transaction() as session:
        await orgs_repo.add_membership(session, org_id, admin_id, role=Role.ADMIN)

    for forbidden in ("admin", "owner"):
        resp = await client.post(
            f"/organizations/{org_id}/invites",
            headers=_headers(admin_token),
            json={"email": f"no-{uuid4().hex[:6]}@example.com", "role": forbidden},
        )
        assert resp.status_code == 403

    already = await client.post(
        f"/organizations/{org_id}/invites",
        headers=_headers(owner_token),
        json={"email": owner_email, "role": "member"},
    )
    assert already.status_code == 409
    assert already.json()["error"]["code"] == "ALREADY_MEMBER"


async def test_removed_member_gets_404_with_another_org_and_401_on_last_org(
    client: AsyncClient,
) -> None:
    _, _, owner_token = await _make_user_and_token(client)
    user_id, _, user_token = await _make_user_and_token(client)

    org1_id = UUID(
        (
            await client.post(
                "/organizations",
                headers=_headers(owner_token),
                json={"name": f"One-{uuid4().hex[:6]}"},
            )
        ).json()["data"]["id"]
    )
    org2_id = UUID(
        (
            await client.post(
                "/organizations",
                headers=_headers(owner_token),
                json={"name": f"Two-{uuid4().hex[:6]}"},
            )
        ).json()["data"]["id"]
    )

    from app.organizations import repository as orgs_repo
    from app.organizations.models import Role

    async with transaction() as session:
        await orgs_repo.add_membership(session, org1_id, user_id, role=Role.MEMBER)
        await orgs_repo.add_membership(session, org2_id, user_id, role=Role.MEMBER)
        await jobs.add(
            session,
            invites.MAIL_INVITE_KIND,
            organization_id=org1_id,
            user_id=user_id,
            payload={"invite_id": str(uuid4())},
        )

    removed1 = await client.delete(
        f"/organizations/{org1_id}/members/{user_id}",
        headers=_headers(owner_token),
    )
    assert removed1.status_code == 204
    assert (
        await client.get(f"/organizations/{org1_id}", headers=_headers(user_token))
    ).status_code == 404
    assert (
        await client.get(f"/organizations/{org2_id}", headers=_headers(user_token))
    ).status_code == 200

    async with transaction() as session:
        leftover_jobs = (
            await session.execute(
                select(func.count())
                .select_from(Job)
                .where(
                    Job.organization_id == org1_id,
                    Job.user_id == user_id,
                    Job.state == "waiting",
                )
            )
        ).scalar_one()
    assert leftover_jobs == 0

    removed2 = await client.delete(
        f"/organizations/{org2_id}/members/{user_id}",
        headers=_headers(owner_token),
    )
    assert removed2.status_code == 204
    assert (await client.get("/me", headers=_headers(user_token))).status_code == 401
