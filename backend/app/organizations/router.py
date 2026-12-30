from typing import Annotated, Literal, cast
from uuid import UUID

from fastapi import APIRouter, Query, Response

from app.auth.dependencies import CurrentUser
from app.database import Session
from app.organizations import service as orgs
from app.organizations import service_invites as invites
from app.organizations.dependencies import AdminMember, CurrentMember, OwnerMember
from app.organizations.schemas import (
    InviteAcceptOut,
    InviteCreateIn,
    InviteListOut,
    InviteLookOut,
    InviteOut,
    InviteTokenIn,
    MemberListOut,
    MemberOut,
    MemberPatchIn,
    MyOrganizationOut,
    OrganizationCreateIn,
    OrganizationDeleteIn,
    OrganizationOut,
    OrganizationPatchIn,
    TeamIn,
    TeamListOut,
    TeamOut,
)
from app.schemas import Data
from app.users.schemas import UserOut

router = APIRouter(tags=["organizations"])


def _role_literal(value: str) -> Literal["member", "lead", "admin", "owner"]:
    return cast(Literal["member", "lead", "admin", "owner"], value)


@router.post("/organizations", status_code=201)
async def create_organization(
    session: Session,
    user: CurrentUser,
    body: OrganizationCreateIn,
) -> Data[OrganizationOut]:
    org, membership = await orgs.create_organization(
        session,
        user,
        name=body.name,
        time_zone=body.time_zone,
    )
    return Data(
        data=OrganizationOut(
            id=org.id,
            name=org.name,
            time_zone=org.time_zone,
            writing_rules=org.writing_rules,
            private_words=org.private_words,
            role=_role_literal(membership.role),
            created_at=org.created_at,
        )
    )


@router.post("/invites/look")
async def look_up_invite(session: Session, body: InviteTokenIn) -> Data[InviteLookOut]:
    invite, org, inviter = await invites.look_up_invite(session, body.token)
    return Data(
        data=InviteLookOut(
            organization_name=org.name,
            invited_by_name=inviter.name if inviter is not None else None,
            email=invite.email,
            role=_role_literal(invite.role),
        )
    )


@router.post("/invites/accept", status_code=201)
async def accept_invite(session: Session, body: InviteTokenIn) -> Data[InviteAcceptOut]:
    token, expires_at, user, org, membership = await invites.accept_invite(session, body.token)
    return Data(
        data=InviteAcceptOut(
            token=token,
            expires_at=expires_at,
            user=UserOut.model_validate(user),
            organization=MyOrganizationOut(
                id=org.id,
                name=org.name,
                time_zone=org.time_zone,
                role=_role_literal(membership.role),
                job_title=membership.job_title,
            ),
        )
    )


@router.get("/organizations/{organization_id}")
async def get_organization(session: Session, member: CurrentMember) -> Data[OrganizationOut]:
    org = await orgs.get_organization(session, member.organization_id)
    return Data(
        data=OrganizationOut(
            id=org.id,
            name=org.name,
            time_zone=org.time_zone,
            writing_rules=org.writing_rules,
            private_words=org.private_words,
            role=_role_literal(member.role),
            created_at=org.created_at,
        )
    )


@router.patch("/organizations/{organization_id}")
async def patch_organization(
    session: Session,
    member: CurrentMember,
    _admin: AdminMember,
    body: OrganizationPatchIn,
) -> Data[OrganizationOut]:
    org = await orgs.update_organization(
        session,
        member.organization_id,
        changes=body.model_dump(exclude_unset=True),
    )
    return Data(
        data=OrganizationOut(
            id=org.id,
            name=org.name,
            time_zone=org.time_zone,
            writing_rules=org.writing_rules,
            private_words=org.private_words,
            role=_role_literal(member.role),
            created_at=org.created_at,
        )
    )


@router.delete("/organizations/{organization_id}", status_code=204)
async def delete_organization(
    session: Session,
    member: CurrentMember,
    _owner: OwnerMember,
    body: OrganizationDeleteIn,
) -> Response:
    await orgs.delete_organization(session, member.organization_id, confirm_name=body.name)
    return Response(status_code=204)


@router.get("/organizations/{organization_id}/members")
async def list_members(
    session: Session,
    member: CurrentMember,
    query: Annotated[str | None, Query(max_length=80)] = None,
    team_id: UUID | None = None,
    offset_id: UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
) -> Data[MemberListOut]:
    rows, has_more, next_offset_id = await orgs.list_members(
        session,
        member.organization_id,
        query=query,
        team_id=team_id,
        offset_id=offset_id,
        limit=limit,
    )
    return Data(
        data=MemberListOut(
            members=[
                MemberOut(
                    user_id=user.id,
                    email=user.email,
                    name=user.name,
                    role=_role_literal(m.role),
                    team_id=m.team_id,
                    job_title=m.job_title,
                    created_at=m.created_at,
                )
                for m, user in rows
            ],
            has_more=has_more,
            next_offset_id=next_offset_id,
        )
    )


@router.patch("/organizations/{organization_id}/members/{user_id}")
async def patch_member(
    session: Session,
    member: CurrentMember,
    user_id: UUID,
    body: MemberPatchIn,
) -> Data[MemberOut]:
    updated, user = await orgs.update_member(
        session,
        member.organization_id,
        actor=member,
        target_user_id=user_id,
        changes=body.model_dump(exclude_unset=True),
    )
    return Data(
        data=MemberOut(
            user_id=user.id,
            email=user.email,
            name=user.name,
            role=_role_literal(updated.role),
            team_id=updated.team_id,
            job_title=updated.job_title,
            created_at=updated.created_at,
        )
    )


@router.delete("/organizations/{organization_id}/members/{user_id}", status_code=204)
async def delete_member(
    session: Session,
    member: CurrentMember,
    user_id: UUID,
) -> Response:
    await orgs.remove_member(
        session,
        member.organization_id,
        actor=member,
        target_user_id=user_id,
    )
    return Response(status_code=204)


@router.get("/organizations/{organization_id}/invites")
async def list_invites(
    session: Session,
    member: CurrentMember,
    _admin: AdminMember,
) -> Data[InviteListOut]:
    rows = await invites.list_pending_invites(session, member.organization_id)
    return Data(data=InviteListOut(invites=[InviteOut.model_validate(row) for row in rows]))


@router.post("/organizations/{organization_id}/invites", status_code=201)
async def create_invite(
    session: Session,
    member: CurrentMember,
    _admin: AdminMember,
    body: InviteCreateIn,
) -> Data[InviteOut]:
    invite = await invites.create_invite(
        session,
        member.organization_id,
        actor=member,
        email=body.email,
        role_name=body.role,
        team_id=body.team_id,
    )
    return Data(data=InviteOut.model_validate(invite))


@router.delete("/organizations/{organization_id}/invites/{invite_id}", status_code=204)
async def delete_invite(
    session: Session,
    member: CurrentMember,
    _admin: AdminMember,
    invite_id: UUID,
) -> Response:
    await invites.delete_invite(session, member.organization_id, invite_id)
    return Response(status_code=204)


@router.get("/organizations/{organization_id}/teams")
async def list_teams(session: Session, member: CurrentMember) -> Data[TeamListOut]:
    rows = await orgs.list_teams(session, member.organization_id)
    return Data(data=TeamListOut(teams=[TeamOut.model_validate(row) for row in rows]))


@router.post("/organizations/{organization_id}/teams", status_code=201)
async def create_team(
    session: Session,
    member: CurrentMember,
    _admin: AdminMember,
    body: TeamIn,
) -> Data[TeamOut]:
    team = await orgs.create_team(session, member.organization_id, body.name)
    return Data(data=TeamOut.model_validate(team))


@router.patch("/organizations/{organization_id}/teams/{team_id}")
async def patch_team(
    session: Session,
    member: CurrentMember,
    _admin: AdminMember,
    team_id: UUID,
    body: TeamIn,
) -> Data[TeamOut]:
    team = await orgs.update_team(session, member.organization_id, team_id, body.name)
    return Data(data=TeamOut.model_validate(team))


@router.delete("/organizations/{organization_id}/teams/{team_id}", status_code=204)
async def delete_team(
    session: Session,
    member: CurrentMember,
    _admin: AdminMember,
    team_id: UUID,
) -> Response:
    await orgs.delete_team(session, member.organization_id, team_id)
    return Response(status_code=204)
