from datetime import date
from uuid import UUID

from app.database import AsyncSession
from app.errors import AppError
from app.events import service as events
from app.features import service as features
from app.features.models import Feature
from app.oauth.models import Connection
from app.organizations import service as orgs
from app.updates import repository as updates_repo
from app.updates.models import Update
from app.users.models import User

MAX_HEADLINE_LENGTH = 160
MAX_DETAIL_LENGTH = 600
DUPLICATE_HOURS = 24
DEFAULT_PAGE_LIMIT = 25
MAX_PAGE_LIMIT = 100


async def send(
    session: AsyncSession,
    connection: Connection,
    feature: str,
    headline: str,
    detail: str = "",
) -> Update:
    if connection.removed_at is not None:
        raise AppError("UNAUTHORIZED", "Connection is no longer active", 401)
    cleaned_headline = headline.strip()
    if not cleaned_headline or len(cleaned_headline) > MAX_HEADLINE_LENGTH:
        raise AppError(
            "VALIDATION_FAILED",
            f"headline must be between 1 and {MAX_HEADLINE_LENGTH} characters",
            422,
        )
    cleaned_detail = detail.strip()
    if len(cleaned_detail) > MAX_DETAIL_LENGTH:
        raise AppError(
            "VALIDATION_FAILED",
            f"detail must be at most {MAX_DETAIL_LENGTH} characters",
            422,
        )
    organization_id = connection.organization_id
    user_id = connection.user_id

    await updates_repo.lock_sender(session, organization_id, user_id)
    duplicate = await updates_repo.find_recent_duplicate(
        session,
        organization_id,
        user_id=user_id,
        headline=cleaned_headline,
        detail=cleaned_detail,
        hours=DUPLICATE_HOURS,
    )
    if duplicate is not None:
        return duplicate

    feature_row = await features.find_or_create(session, organization_id, feature)
    created = await updates_repo.insert_update(
        session,
        organization_id,
        user_id=user_id,
        connection_id=connection.id,
        feature_id=feature_row.id,
        headline=cleaned_headline,
        detail=cleaned_detail,
    )
    events.tell_organization(session, organization_id, "update", created.id)
    return created


async def list_page(
    session: AsyncSession,
    organization_id: UUID,
    *,
    query: str | None = None,
    feature_ids: list[UUID] | None = None,
    user_ids: list[UUID] | None = None,
    from_day: date | None = None,
    to_day: date | None = None,
    offset_id: UUID | None = None,
    limit: int = DEFAULT_PAGE_LIMIT,
) -> tuple[list[tuple[Update, Feature, User]], bool, UUID | None]:
    if from_day is not None and to_day is not None and from_day > to_day:
        raise AppError("VALIDATION_FAILED", "from must be on or before to", 422)
    bounded_limit = max(1, min(limit, MAX_PAGE_LIMIT))
    org = await orgs.get_organization(session, organization_id)
    cleaned_query = query.strip() if query else None
    rows, has_more, next_offset_id, cursor_missing = await updates_repo.list_updates(
        session,
        organization_id,
        time_zone=org.time_zone,
        query=cleaned_query or None,
        feature_ids=feature_ids or None,
        user_ids=user_ids or None,
        from_day=from_day,
        to_day=to_day,
        offset_id=offset_id,
        limit=bounded_limit,
    )
    if cursor_missing:
        raise AppError("CURSOR_NOT_FOUND", "Page cursor was not found", 404)
    return rows, has_more, next_offset_id


async def get(
    session: AsyncSession,
    organization_id: UUID,
    update_id: UUID,
) -> tuple[Update, Feature, User]:
    found = await updates_repo.get_with_details(session, organization_id, update_id)
    if found is None:
        raise AppError("UPDATE_NOT_FOUND", "Update not found", 404)
    return found


async def delete(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    update_id: UUID,
) -> None:
    existing = await updates_repo.get_by_id(session, organization_id, update_id)
    if existing is None:
        raise AppError("UPDATE_NOT_FOUND", "Update not found", 404)
    if existing.user_id != user_id:
        raise AppError("FORBIDDEN", "Only the sender can delete this update", 403)
    deleted = await updates_repo.delete_update(session, organization_id, update_id)
    if deleted:
        events.tell_organization(session, organization_id, "update", update_id)
