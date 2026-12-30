from typing import Literal, cast

from fastapi import APIRouter

from app.auth.dependencies import CurrentUser
from app.database import Session
from app.organizations import service as orgs
from app.organizations.schemas import MeOut, MyOrganizationOut
from app.schemas import Data
from app.users import service as users
from app.users.schemas import MePatchIn

router = APIRouter(tags=["users"])


def _role_literal(value: str) -> Literal["member", "lead", "admin", "owner"]:
    return cast(Literal["member", "lead", "admin", "owner"], value)


@router.get("/me")
async def get_me(session: Session, user: CurrentUser) -> Data[MeOut]:
    rows = await orgs.list_for_user(session, user.id)
    return Data(
        data=MeOut(
            id=user.id,
            email=user.email,
            name=user.name,
            time_zone=user.time_zone,
            organizations=[
                MyOrganizationOut(
                    id=org.id,
                    name=org.name,
                    time_zone=org.time_zone,
                    role=_role_literal(membership.role),
                    job_title=membership.job_title,
                )
                for org, membership in rows
            ],
        )
    )


@router.patch("/me")
async def patch_me(session: Session, user: CurrentUser, body: MePatchIn) -> Data[MeOut]:
    changes = body.model_dump(exclude_unset=True)
    updated = await users.update_me(
        session,
        user.id,
        name=changes.get("name"),
        time_zone=changes.get("time_zone"),
    )
    rows = await orgs.list_for_user(session, updated.id)
    return Data(
        data=MeOut(
            id=updated.id,
            email=updated.email,
            name=updated.name,
            time_zone=updated.time_zone,
            organizations=[
                MyOrganizationOut(
                    id=org.id,
                    name=org.name,
                    time_zone=org.time_zone,
                    role=_role_literal(membership.role),
                    job_title=membership.job_title,
                )
                for org, membership in rows
            ],
        )
    )
