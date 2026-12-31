from collections import defaultdict
from collections.abc import Sequence
from datetime import date, timedelta
from uuid import UUID

from app.chat import service as chat
from app.database import AsyncSession
from app.errors import AppError
from app.launches import repository as launches_repo
from app.launches import service as launches
from app.launches.models import Launch
from app.launches.service import OpenLaunch
from app.organizations import service as orgs
from app.organizations.models import Membership
from app.posts import service as posts
from app.posts import service_drafts as drafts
from app.posts import service_launches as launch_posts
from app.posts.models import Post
from app.users import service as users

MOST_PARTS = 8
DAYS_AFTER = 5
SATURDAY = 5
DAY_REASON = "It is part of a launch"


def _write_day(day: date) -> str:
    return f"{day:%A}, {day.day} {day:%B}"


def _name_post(post: Post) -> str:
    return f"your post “{post.topic}”" if post.topic else "your post"


def add_working_days(day: date, count: int) -> date:
    while count > 0:
        day += timedelta(days=1)
        count -= day.weekday() < SATURDAY
    return day


def count_working_days(first: date, last: date) -> int:
    days = (first + timedelta(days=number) for number in range(1, (last - first).days + 1))
    return sum(day.weekday() < SATURDAY for day in days)


async def list_free_days(session: AsyncSession, launch: Launch, user_id: UUID) -> list[date]:
    first = max(launch.day, await users.read_today(session, user_id))
    days = [add_working_days(first, count) for count in range(DAYS_AFTER + 1)]
    filters = posts.read_filters(user_id, user_ids=[user_id], first_day=days[0], last_day=days[-1])
    rows, _, _ = await posts.list_page(
        session, launch.organization_id, filters, limit=posts.MOST_DAYS
    )
    taken = {row[0].day for row in rows if row[0].launch_id != launch.id}
    return [day for day in days if day not in taken]


async def _tell_author(session: AsyncSession, launch: Launch, user_id: UUID, text: str) -> None:
    await chat.save_unasked(
        session, launch.organization_id, user_id, text=text, run=f"launch:{launch.id}:"
    )


async def add_part(
    session: AsyncSession,
    launch: Launch,
    user_id: UUID,
    day: date,
    *,
    by: UUID,
    topic: str = "",
    angle: str = "",
    update_ids: Sequence[UUID] = (),
) -> Post:
    owner = launch.organization_id, user_id
    opened = await posts.create(
        session,
        *owner,
        topic=topic,
        angle=angle,
        day=day,
        day_reason=DAY_REASON,
        update_ids=update_ids,
        launch_id=launch.id,
        by=by,
    )
    await drafts.start(session, *owner, opened.post.id)
    if user_id != by:
        await chat.add_action(
            session,
            *owner,
            key=f"launch:{launch.id}:{opened.post.id}",
            kind="post_planned",
            target_id=opened.post.id,
            after={"topic": topic, "day": day.isoformat(), "reason": DAY_REASON},
        )
    return opened.post


async def tell_added(session: AsyncSession, launch: Launch, user_id: UUID) -> None:
    await _tell_author(
        session,
        launch,
        user_id,
        f"You are part of the launch of “{launch.name}” on {_write_day(launch.day)}. "
        "I am writing your draft now, and it will be in Write in a few minutes.",
    )


async def _lock_member(session: AsyncSession, organization_id: UUID, user_id: UUID) -> Membership:
    try:
        await orgs.lock_member(session, organization_id, user_id)
        return await orgs.get_member(session, organization_id, user_id)
    except AppError as error:
        raise AppError("MEMBER_NOT_FOUND", "Member not found", 404) from error


async def lock_writer(session: AsyncSession, organization_id: UUID, user_id: UUID) -> Membership:
    member = await _lock_member(session, organization_id, user_id)
    if not member.writes_posts:
        raise AppError("WRITES_NO_POSTS", "They turned off that Melos writes posts for them", 409)
    return member


async def add_person(
    session: AsyncSession, organization_id: UUID, by: UUID, launch_id: UUID, user_id: UUID
) -> OpenLaunch:
    launch = await launches.lock(session, organization_id, launch_id)
    parts = (await launches.get(session, organization_id, launch_id)).posts
    if len(parts) >= MOST_PARTS:
        raise AppError("TOO_MANY_PARTS", f"A launch has {MOST_PARTS} posts at most", 409)
    if any(author.id == user_id for _, author, _ in parts):
        raise AppError("ALREADY_IN_LAUNCH", "They already have a part in this launch", 409)
    await lock_writer(session, organization_id, user_id)
    free = await list_free_days(session, launch, user_id)
    if not free:
        raise AppError("NO_FREE_DAY", "They already have a post on every day of that week", 409)
    await add_part(session, launch, user_id, free[0], by=by)
    if user_id != by:
        await tell_added(session, launch, user_id)
    launches.tell(session, organization_id, launch_id)
    return await launches.get(session, organization_id, launch_id)


async def _move_along(
    session: AsyncSession, launch: Launch, old_day: date, parts: Sequence[Post], *, by: UUID
) -> dict[UUID, list[str]]:
    said: defaultdict[UUID, list[str]] = defaultdict(list)
    given: defaultdict[UUID, set[date]] = defaultdict(set)
    for post in parts:
        steps = count_working_days(old_day, post.day) if post.day else 0
        wanted = add_working_days(launch.day, steps)
        wanted = max(wanted, await users.read_today(session, post.user_id))
        free = [
            day
            for day in await list_free_days(session, launch, post.user_id)
            if day not in given[post.user_id]
        ]
        day = next((day for day in free if day >= wanted), free[-1] if free else wanted)
        given[post.user_id].add(day)
        if day != post.day:
            await launch_posts.move(session, post, day, by=by)
            said[post.user_id].append(
                f"The launch of “{launch.name}” is now on {_write_day(launch.day)}, so "
                f"{_name_post(post)} moved to {_write_day(day)}."
            )
    return said


async def change(
    session: AsyncSession,
    organization_id: UUID,
    by: UUID,
    launch_id: UUID,
    *,
    name: str | None,
    day: date | None,
    facts: str | None,
) -> OpenLaunch:
    launch = await launches.lock(session, organization_id, launch_id)
    old_day = launch.day
    is_moved = day is not None and day != launch.day
    is_retold = (name or launch.name, facts or launch.facts) != (launch.name, launch.facts)
    if not is_moved and not is_retold:
        return await launches.get(session, organization_id, launch_id)
    if is_moved and day is not None:
        await launches.check_day(session, by, day)
    await launches_repo.update_launch(
        session,
        organization_id,
        launch_id,
        name=name or launch.name,
        day=day or launch.day,
        facts=facts or launch.facts,
    )
    launch = await launches.lock(session, organization_id, launch_id)
    parts = await launch_posts.lock_open_parts(session, organization_id, launch_id)
    said: defaultdict[UUID, list[str]] = defaultdict(list)
    if is_moved:
        said.update(await _move_along(session, launch, old_day, parts, by=by))
    for post in parts if is_retold else ():
        if not await launch_posts.write_untouched_again(session, post):
            said[post.user_id].append(
                f"What is true about the launch of “{launch.name}” changed. You edited "
                f"{_name_post(post)} yourself, so I left it alone. Check whether it still fits."
            )
    for user_id, lines in said.items():
        if user_id != by:
            await _tell_author(session, launch, user_id, " ".join(lines))
    launches.tell(session, organization_id, launch_id)
    return await launches.get(session, organization_id, launch_id)


async def change_part(
    session: AsyncSession,
    organization_id: UUID,
    by: UUID,
    launch_id: UUID,
    post_id: UUID,
    *,
    topic: str | None,
    day: date | None,
) -> OpenLaunch:
    launch = await launches.lock(session, organization_id, launch_id)
    post = await launch_posts.lock_part(session, organization_id, launch_id, post_id)
    if post.state == "posted":
        raise AppError("ALREADY_POSTED", "This post is already on LinkedIn", 409)
    said: list[str] = []
    if day is not None and day != post.day:
        if day < launch.day:
            raise AppError("VALIDATION_FAILED", "Choose the day of the launch or a later one", 422)
        await launch_posts.move(session, post, day, by=by)
        said.append(f"It is now planned for {_write_day(day)}.")
    if topic is not None and topic != post.topic:
        others = (await launches.get(session, organization_id, launch_id)).posts
        if any(
            other.id != post_id and other.topic.casefold() == topic.casefold()
            for other, _, _ in others
        ):
            raise AppError("SAME_PART", "Someone else already tells that part", 409)
        await launch_posts.change_topic(session, post, topic)
        said.append(
            f"Your part is now “{topic}”, and I am writing it again."
            if await launch_posts.write_untouched_again(session, post)
            else f"Your part is now “{topic}”. You edited the text yourself, so I left it alone."
        )
    if said:
        if post.user_id != by:
            start = f"Something changed in the launch of “{launch.name}” for {_name_post(post)}."
            await _tell_author(session, launch, post.user_id, " ".join([start, *said]))
        launches.tell(session, organization_id, launch_id)
    return await launches.get(session, organization_id, launch_id)


async def _leave_out(
    session: AsyncSession, launch: Launch, post: Post, *, by: UUID, why: str
) -> None:
    is_deleted = await launch_posts.leave_out(session, post, by=by)
    if post.user_id == by or post.state == "posted":
        return
    what = (
        f"You hadn't edited {_name_post(post)} yourself, so it was deleted with it. "
        "You can still get it back in Write, under Deleted."
        if is_deleted
        else f"You edited {_name_post(post)} yourself, so it stays in Write."
    )
    await _tell_author(session, launch, post.user_id, f"{why} {what}")


async def leave_out(
    session: AsyncSession, organization_id: UUID, by: UUID, launch_id: UUID, post_id: UUID
) -> OpenLaunch:
    launch = await launches.lock(session, organization_id, launch_id)
    post = await launch_posts.lock_part(session, organization_id, launch_id, post_id)
    why = f"You are no longer part of the launch of “{launch.name}”."
    await _leave_out(session, launch, post, by=by, why=why)
    launches.tell(session, organization_id, launch_id)
    return await launches.get(session, organization_id, launch_id)


async def delete(session: AsyncSession, organization_id: UUID, by: UUID, launch_id: UUID) -> None:
    launch = await launches.lock(session, organization_id, launch_id)
    for post in await launch_posts.lock_open_parts(session, organization_id, launch_id):
        why = f"The launch of “{launch.name}” was deleted."
        await _leave_out(session, launch, post, by=by, why=why)
    await launches_repo.delete_launch(session, organization_id, launch_id)
    launches.tell(session, organization_id, launch_id)
