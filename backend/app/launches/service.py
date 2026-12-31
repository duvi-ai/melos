from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from uuid import UUID

from app.database import AsyncSession
from app.errors import AppError
from app.events import service as events
from app.jobs import service as jobs
from app.launches import repository as launches_repo
from app.launches.models import Launch
from app.paging import check_cursor, cut_page
from app.posts import service_launches as launch_posts
from app.posts.service import PostRow
from app.users import service as users

PLAN_KIND = "agent.angles"


@dataclass(frozen=True)
class OpenLaunch:
    launch: Launch
    posts: list[PostRow]
    is_planning: bool
    has_failed: bool


def get_plan_key(launch_id: UUID) -> str:
    return f"launch:{launch_id}"


async def _open(
    session: AsyncSession, organization_id: UUID, launches: Sequence[Launch]
) -> list[OpenLaunch]:
    if not launches:
        return []
    keys = [get_plan_key(launch.id) for launch in launches]
    parts = await launch_posts.list_parts(
        session, organization_id, [launch.id for launch in launches]
    )
    planning = await jobs.list_active_locks(session, organization_id, PLAN_KIND, keys)
    failed = await jobs.list_stopped(session, organization_id, keys)
    return [
        OpenLaunch(launch, parts[launch.id], key in planning, key in failed)
        for launch, key in zip(launches, keys, strict=True)
    ]


async def list_page(
    session: AsyncSession, organization_id: UUID, *, offset_id: UUID | None, limit: int
) -> tuple[list[OpenLaunch], bool, UUID | None]:
    cursor = None
    if offset_id is not None:
        cursor = check_cursor(await launches_repo.get_launch(session, organization_id, offset_id))
    rows = await launches_repo.list_launches(session, organization_id, cursor=cursor, limit=limit)
    page, has_more, next_offset_id = cut_page(rows, limit, lambda launch: launch.id)
    return await _open(session, organization_id, page), has_more, next_offset_id


async def get(session: AsyncSession, organization_id: UUID, launch_id: UUID) -> OpenLaunch:
    launch = await launches_repo.get_launch(session, organization_id, launch_id)
    if launch is None:
        raise AppError("LAUNCH_NOT_FOUND", "Launch not found", 404)
    [opened] = await _open(session, organization_id, [launch])
    return opened


async def lock(session: AsyncSession, organization_id: UUID, launch_id: UUID) -> Launch:
    launch = await launches_repo.lock_launch(session, organization_id, launch_id)
    if launch is None:
        raise AppError("LAUNCH_NOT_FOUND", "Launch not found", 404)
    return launch


async def check_day(session: AsyncSession, user_id: UUID, day: date) -> None:
    if day < await users.read_today(session, user_id):
        raise AppError("VALIDATION_FAILED", "Choose today or a later day", 422)


def tell(session: AsyncSession, organization_id: UUID, launch_id: UUID) -> None:
    events.tell_organization(session, organization_id, "launch", launch_id)


async def add(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    name: str,
    day: date,
    facts: str,
) -> OpenLaunch:
    await check_day(session, user_id, day)
    launch = await launches_repo.add_launch(
        session, organization_id, user_id, name=name, day=day, facts=facts
    )
    key = get_plan_key(launch.id)
    await jobs.add(
        session,
        PLAN_KIND,
        organization_id=organization_id,
        user_id=user_id,
        payload={"launch_id": str(launch.id)},
        lock_key=key,
        once_key=key,
    )
    tell(session, organization_id, launch.id)
    return await get(session, organization_id, launch.id)


async def plan_again(session: AsyncSession, organization_id: UUID, launch_id: UUID) -> OpenLaunch:
    await lock(session, organization_id, launch_id)
    if await jobs.restart(session, organization_id, get_plan_key(launch_id)):
        tell(session, organization_id, launch_id)
    return await get(session, organization_id, launch_id)
