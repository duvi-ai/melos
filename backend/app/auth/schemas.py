from datetime import datetime

from app.schemas import Body, Out, Token
from app.users.schemas import Email, UserOut


class LinkRequestIn(Body):
    email: Email


class SessionCreateIn(Body):
    token: Token


class SessionOut(Out):
    token: str
    expires_at: datetime
    user: UserOut
