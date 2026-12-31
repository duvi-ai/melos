from uuid import UUID

from app.bell import repository as bell_repo
from app.bell.repository import BellRow
from app.database import AsyncSession
from app.paging import check_cursor, cut_page


async def list_page(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    offset_id: UUID | None = None,
    limit: int,
) -> tuple[list[BellRow], bool, UUID | None]:
    cursor = None
    if offset_id is not None:
        cursor = check_cursor(
            await bell_repo.get_cursor(session, organization_id, user_id, offset_id)
        )
    found = [
        *await bell_repo.list_comments(
            session, organization_id, user_id, cursor=cursor, limit=limit
        ),
        *await bell_repo.list_questions(
            session, organization_id, user_id, cursor=cursor, limit=limit
        ),
    ]
    found.sort(key=lambda row: (row.created_at, row.id), reverse=True)
    return cut_page(found[: limit + 1], limit, lambda row: row.id)
