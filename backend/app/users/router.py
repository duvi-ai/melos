from fastapi import APIRouter

from app.auth.dependencies import CurrentUser
from app.database import Session
from app.organizations import service as orgs
from app.organizations.schemas import MeOut, MyOrganizationOut
from app.schemas import Data
from app.users import service as users
from app.users.schemas import MePatchIn

router = APIRouter(tags=["users"])


async def _me(session: Session, user: CurrentUser) -> Data[MeOut]:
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
                    role=membership.role,
                    job_title=membership.job_title,
                )
                for org, membership in rows
            ],
        )
    )


@router.get("/me")
async def get_me(session: Session, user: CurrentUser) -> Data[MeOut]:
    return await _me(session, user)


@router.patch("/me")
async def patch_me(session: Session, user: CurrentUser, body: MePatchIn) -> Data[MeOut]:
    changes = body.model_dump(exclude_unset=True)
    updated = await users.update_me(
        session,
        user.id,
        name=changes.get("name"),
        time_zone=changes.get("time_zone"),
    )
    return await _me(session, updated)
