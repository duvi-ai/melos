from fastapi import APIRouter

from app.auth.dependencies import CurrentUser
from app.database import Session
from app.schemas import Data
from app.users import service as users
from app.users.schemas import MePatchIn, UserOut

router = APIRouter(tags=["users"])


@router.get("/me")
async def get_me(user: CurrentUser) -> Data[UserOut]:
    return Data(data=UserOut.model_validate(user))


@router.patch("/me")
async def patch_me(session: Session, user: CurrentUser, body: MePatchIn) -> Data[UserOut]:
    changes = body.model_dump(exclude_unset=True)
    updated = await users.update_me(
        session,
        user.id,
        name=changes.get("name"),
        time_zone=changes.get("time_zone"),
    )
    return Data(data=UserOut.model_validate(updated))
