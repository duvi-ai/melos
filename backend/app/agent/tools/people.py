from app.agent.tools import Work
from app.database import AsyncSession
from app.errors import AppError
from app.organizations import service as orgs
from app.users import service as users
from app.users.models import User

ME = "me"
MOST_NAMED = 20


async def find_person(session: AsyncSession, work: Work, name: str) -> User:
    if name.lower() == ME:
        return (await users.get_by_ids(session, [work.user_id]))[work.user_id]
    found, _, _ = await orgs.list_members(
        session, work.organization_id, query=name, team_id=None, offset_id=None, limit=MOST_NAMED
    )
    same = [row for row in found if name.lower() in (row[1].name.lower(), row[1].email)]
    match same or found:
        case [(_, only)]:
            return only
        case []:
            everyone, _, _ = await orgs.list_members(
                session,
                work.organization_id,
                query=None,
                team_id=None,
                offset_id=None,
                limit=MOST_NAMED,
            )
            names = ", ".join(user.name for _, user in everyone)
            raise AppError(
                "MEMBER_NOT_FOUND", f"Nobody here is called {name}. Some who are: {names}.", 404
            )
        case several:
            names = "; ".join(
                f"{user.name}, {member.job_title or 'no job given'}, {user.email}"
                for member, user in several
            )
            raise AppError(
                "VALIDATION_FAILED",
                f"Several people match {name}: {names}. Ask the person which one they mean, "
                "or call again with the email address.",
                422,
            )
