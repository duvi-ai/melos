from datetime import UTC, date, datetime, timedelta
from uuid import UUID

from app.database import AsyncSession
from app.errors import AppError
from app.events import service as events
from app.features import service as features
from app.features.models import Feature
from app.jobs import service as jobs
from app.oauth.models import Connection
from app.organizations import service as orgs
from app.paging import check_cursor, cut_page
from app.updates import repository as updates_repo
from app.updates.models import Update
from app.updates.repository import UpdateFilters, UpdateRow

EMBED_KIND = "search.embed"
NEW_WORK_KIND = "agent.new_work"
QUIET_FOR = timedelta(minutes=30)
WAIT_AT_MOST = timedelta(hours=2)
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
    await jobs.add(
        session,
        EMBED_KIND,
        organization_id=organization_id,
        payload={"update_id": str(sent.id)},
    )
    if (await orgs.get_member(session, organization_id, user_id)).writes_posts:
        await jobs.push_back(
            session,
            NEW_WORK_KIND,
            organization_id=organization_id,
            user_id=user_id,
            run_at=datetime.now(UTC) + QUIET_FOR,
            lock_key=f"wake:{organization_id}:{user_id}",
            once_key=f"new_work:{organization_id}:{user_id}",
            longest=WAIT_AT_MOST,
        )
    events.tell_organization(session, organization_id, "update", sent.id)
    return sent, sent_to


async def read_filters(
    session: AsyncSession,
    organization_id: UUID,
    *,
    feature_ids: list[UUID] | None = None,
    feature: str = "",
    user_ids: list[UUID] | None = None,
    person: str = "",
    from_day: date | None = None,
    to_day: date | None = None,
) -> UpdateFilters:
    start, end = await orgs.read_days(session, organization_id, from_day, to_day)
    return UpdateFilters(
        feature_ids=feature_ids,
        feature_key=features.get_name_key(feature),
        user_ids=user_ids,
        person=person,
        start=start,
        end=end,
    )


async def list_page(
    session: AsyncSession,
    organization_id: UUID,
    filters: UpdateFilters,
    *,
    offset_id: UUID | None = None,
    limit: int,
) -> tuple[list[UpdateRow], bool, UUID | None]:
    cursor = None
    if offset_id is not None:
        cursor, _, _ = check_cursor(
            await updates_repo.get_update(session, organization_id, offset_id)
        )
    rows = await updates_repo.list_updates(
        session, organization_id, filters, cursor=cursor, limit=limit
    )
    return cut_page(rows, limit, lambda row: row[0].id)


async def list_by_ids(
    session: AsyncSession, organization_id: UUID, update_ids: list[UUID]
) -> list[UpdateRow]:
    rows = {
        row[0].id: row
        for row in await updates_repo.list_by_ids(session, organization_id, update_ids)
    }
    return [rows[update_id] for update_id in update_ids if update_id in rows]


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
    embedding = await updates_repo.delete_update(session, organization_id, update_id)
    if embedding is not None:
        await orgs.move_average(session, organization_id, embedding, -1)
        await features.move_average(session, organization_id, update.feature_id, embedding, -1)
    events.tell_organization(session, organization_id, "update", update_id)
