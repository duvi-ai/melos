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
        cursor = check_cursor(await bell_repo.get_comment(session, organization_id, offset_id))
    found = await bell_repo.list_waiting(
        session, organization_id, user_id, cursor=cursor, limit=limit
    )
    return cut_page(found, limit, lambda row: row[0].id)
