from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from itertools import chain
from uuid import UUID

from app.database import AsyncSession
from app.errors import AppError
from app.events import service as events
from app.jobs import service as jobs
from app.jobs.models import Job
from app.launches import repository as launches_repo
from app.launches.models import Launch
from app.paging import check_cursor, cut_page
from app.posts.service import launches as launch_posts
from app.posts.service.posts import PostRow
from app.users import service as users
from app.users.models import User

PLAN_KIND = "agent.angles"
PLANNING = {"waiting", "running"}


@dataclass(frozen=True)
class OpenLaunch:
    launch: Launch
    posts: list[PostRow]
    plan: Job | None
    considered: list[User]

    @property
    def is_planning(self) -> bool:
        return self.plan is not None and self.plan.state in PLANNING

    @property
    def has_failed(self) -> bool:
        return self.plan is not None and self.plan.state == "stopped"

    @property
    def retry_at(self) -> datetime | None:
        if self.plan is None or self.plan.state != "waiting":
            return None
        return self.plan.run_at if self.plan.run_at > datetime.now(UTC) else None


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
    plans = await jobs.get_by_keys(session, organization_id, keys)
    considered = {
        key: [UUID(user_id) for user_id in plan.payload.get("considered", [])]
        for key, plan in plans.items()
        if plan.state in PLANNING
    }
    people = await users.get_by_ids(session, list(chain.from_iterable(considered.values())))
    return [
        OpenLaunch(
            launch,
            parts[launch.id],
            plans.get(key),
            [people[user_id] for user_id in considered.get(key, []) if user_id in people],
        )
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


async def tell_considered(
    session: AsyncSession,
    organization_id: UUID,
    launch_id: UUID,
    job_id: UUID,
    token: str,
    user_ids: Sequence[UUID],
) -> None:
    values = {"considered": [str(user_id) for user_id in user_ids]}
    await jobs.add_to_payload(session, job_id, token, values)
    tell(session, organization_id, launch_id)


async def plan_again(session: AsyncSession, organization_id: UUID, launch_id: UUID) -> OpenLaunch:
    await lock(session, organization_id, launch_id)
    key = get_plan_key(launch_id)
    if await jobs.restart(session, organization_id, key) or await jobs.start_now(
        session, organization_id, key
    ):
        tell(session, organization_id, launch_id)
    return await get(session, organization_id, launch_id)
