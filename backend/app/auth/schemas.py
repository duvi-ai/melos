from datetime import datetime
from typing import Annotated

from pydantic import Field

from app.schemas import Body, Out
from app.users.schemas import Email, UserOut

MAX_TOKEN_LENGTH = 256


class LinkRequestIn(Body):
    email: Email


class SessionCreateIn(Body):
    token: Annotated[str, Field(min_length=1, max_length=MAX_TOKEN_LENGTH)]


class SessionOut(Out):
    token: str
    expires_at: datetime
    user: UserOut
