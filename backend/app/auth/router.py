from fastapi import APIRouter, Response

from app.auth import service as auth
from app.auth.dependencies import CurrentToken, CurrentUser
from app.auth.schemas import LinkRequestIn, SessionCreateIn, SessionOut
from app.database import Session
from app.schemas import Data
from app.users.schemas import UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/links", status_code=204)
async def request_link(session: Session, body: LinkRequestIn) -> Response:
    await auth.request_link(session, body.email)
    return Response(status_code=204)


@router.post("/sessions", status_code=201)
async def create_session(session: Session, body: SessionCreateIn) -> Data[SessionOut]:
    token, expires_at, user = await auth.create_session_from_link(session, body.token)
    return Data(
        data=SessionOut(
            token=token,
            expires_at=expires_at,
            user=UserOut.model_validate(user),
        )
    )


@router.delete("/sessions/current", status_code=204)
async def delete_current_session(
    session: Session,
    _user: CurrentUser,
    token: CurrentToken,
) -> Response:
    await auth.sign_out(session, token)
    return Response(status_code=204)
