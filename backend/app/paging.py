from collections.abc import Callable
from uuid import UUID

from app.errors import AppError


def check_cursor[Row](row: Row | None) -> Row:
    if row is None:
        raise AppError("CURSOR_NOT_FOUND", "Page cursor was not found", 404)
    return row


def cut_page[Row](
    rows: list[Row], limit: int, get_id: Callable[[Row], UUID]
) -> tuple[list[Row], bool, UUID | None]:
    page = rows[:limit]
    has_more = len(rows) > limit
    return page, has_more, get_id(page[-1]) if has_more else None
