from collections.abc import Callable, Coroutine
from typing import Annotated, Any
from uuid import UUID

from fastapi import Depends

from app.auth.dependencies import CurrentUser
from app.database import Session
from app.errors import AppError
from app.organizations import service as orgs
from app.organizations.models import ROLE_ORDER, Membership, Role


async def get_current_member(
    organization_id: UUID,
    session: Session,
    user: CurrentUser,
) -> Membership:
    return await orgs.get_member(session, organization_id, user.id)


CurrentMember = Annotated[Membership, Depends(get_current_member)]


def require(role: Role) -> Callable[[Membership], Coroutine[Any, Any, Membership]]:
    async def check(member: CurrentMember) -> Membership:
        if ROLE_ORDER[Role(member.role)] < ROLE_ORDER[role]:
            raise AppError("FORBIDDEN", "Your role cannot do this", 403)
        return member

    return check


LeadMember = Annotated[Membership, Depends(require(Role.LEAD))]
AdminMember = Annotated[Membership, Depends(require(Role.ADMIN))]
OwnerMember = Annotated[Membership, Depends(require(Role.OWNER))]
