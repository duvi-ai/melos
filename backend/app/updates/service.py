from datetime import date, datetime, time, timedelta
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
from app.updates.repository import UpdateRow

SAME_UPDATE_WITHIN = timedelta(hours=24)


async def send(
    session: AsyncSession,
    connection: Connection,
    *,
    feature: str,
    headline: str,
    detail: str = "",
) -> tuple[Update, Feature]:
    organization_id, user_id = connection.organization_id, connection.user_id
    await updates_repo.lock_sender(session, organization_id, user_id)
    same = await updates_repo.get_same_since(
        session,
        organization_id,
        user_id,
        headline=headline,
        detail=detail,
        since=SAME_UPDATE_WITHIN,
    )
    if same is not None:
        return same[0], same[1]

    sent_to = await features.find_or_create(session, organization_id, feature)
    sent = await updates_repo.insert_update(
        session,
        organization_id,
        user_id,
        connection_id=connection.id,
        feature_id=sent_to.id,
        headline=headline,
        detail=detail,
    )
    events.tell_organization(session, organization_id, "update", sent.id)
    return sent, sent_to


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
    limit: int,
) -> tuple[list[UpdateRow], bool, UUID | None]:
    if from_day and to_day and from_day > to_day:
        raise AppError("VALIDATION_FAILED", "The first day is after the last", 422)
    zone = await orgs.get_time_zone(session, organization_id)
    rows, has_more, next_offset_id, cursor_missing = await updates_repo.list_updates(
        session,
        organization_id,
        query=query,
        feature_ids=feature_ids,
        user_ids=user_ids,
        start=datetime.combine(from_day, time.min, zone) if from_day else None,
        end=datetime.combine(to_day + timedelta(days=1), time.min, zone) if to_day else None,
        offset_id=offset_id,
        limit=limit,
    )
    if cursor_missing:
        raise AppError("CURSOR_NOT_FOUND", "Page cursor was not found", 404)
    return rows, has_more, next_offset_id


async def search(
    session: AsyncSession,
    organization_id: UUID,
    *,
    query: str,
    feature: str,
    person: str,
    since: date | None,
    limit: int,
) -> list[UpdateRow]:
    zone = await orgs.get_time_zone(session, organization_id)
    rows, _, _, _ = await updates_repo.list_updates(
        session,
        organization_id,
        query=query,
        feature_key=features.get_name_key(feature),
        person=person,
        start=datetime.combine(since, time.min, zone) if since else None,
        limit=limit,
    )
    return rows


async def get(session: AsyncSession, organization_id: UUID, update_id: UUID) -> UpdateRow:
    row = await updates_repo.get_update(session, organization_id, update_id)
    if row is None:
        raise AppError("UPDATE_NOT_FOUND", "Update not found", 404)
    return row


async def delete(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    update_id: UUID,
) -> None:
    update, _, _ = await get(session, organization_id, update_id)
    if update.user_id != user_id:
        raise AppError("FORBIDDEN", "Only the person who sent an update can delete it", 403)
    await updates_repo.delete_update(session, organization_id, update_id)
    events.tell_organization(session, organization_id, "update", update_id)
