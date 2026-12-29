from typing import Annotated

from fastapi import Depends, Header

from app.auth import service as auth
from app.database import Session
from app.errors import AppError
from app.users.models import User


def get_bearer_token(authorization: Annotated[str | None, Header()] = None) -> str:
    if not authorization:
        raise AppError("UNAUTHORIZED", "Sign in to continue", 401)
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise AppError("UNAUTHORIZED", "Sign in to continue", 401)
    return token.strip()


CurrentToken = Annotated[str, Depends(get_bearer_token)]


async def get_current_user(session: Session, token: CurrentToken) -> User:
    return await auth.authenticate(session, token)


CurrentUser = Annotated[User, Depends(get_current_user)]
