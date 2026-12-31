from typing import Any, Literal
from uuid import UUID

from app.chat.models import AgentAction
from app.chat.service import chat
from app.database import AsyncSession
from app.errors import AppError
from app.events import service as events
from app.organizations import service as orgs
from app.organizations.models import Role
from app.posts.service import posts
from app.users import service as users

type Page = Literal["post", "profile", "settings", "people", "launch", "launches", "updates"]
type Fields = dict[str, Any]

ABOUT_THEM = {"name", "time_zone"}


async def _read_post(
    session: AsyncSession, organization_id: UUID, user_id: UUID, post_id: UUID
) -> Fields:
    post = (await posts.get(session, organization_id, user_id, post_id)).post
    return {
        "topic": post.topic,
        "posted": post.state == "posted",
        "deleted": post.deleted_at is not None,
    }


async def _read_profile(session: AsyncSession, organization_id: UUID, user_id: UUID) -> Fields:
    member = await orgs.get_member(session, organization_id, user_id)
    person = (await users.get_by_ids(session, [user_id]))[user_id]
    return {
        "name": person.name,
        "time_zone": person.time_zone,
        "job_title": member.job_title,
        "about": member.about,
        "banned_words": list(member.banned_words),
        "writes_posts": member.writes_posts,
    }


async def _read_settings(session: AsyncSession, organization_id: UUID) -> Fields:
    organization = await orgs.get_organization(session, organization_id)
    return {
        "name": organization.name,
        "time_zone": organization.time_zone,
        "writing_rules": organization.writing_rules,
        "private_words": list(organization.private_words),
    }


async def _read_member(session: AsyncSession, organization_id: UUID, user_id: UUID) -> Fields:
    member = await orgs.get_member(session, organization_id, user_id)
    return {
        "role": member.role,
        "team_id": str(member.team_id) if member.team_id else None,
        "job_title": member.job_title,
    }


async def _read(
    session: AsyncSession, organization_id: UUID, user_id: UUID, page: Page, target_id: UUID
) -> Fields:
    match page:
        case "post":
            return await _read_post(session, organization_id, user_id, target_id)
        case "profile":
            return await _read_profile(session, organization_id, user_id)
        case "settings":
            return await _read_settings(session, organization_id)
        case "people":
            return await _read_member(session, organization_id, target_id)
        case _:
            raise AppError("CANNOT_UNDO", "This can't be undone", 409)


async def _apply_to_post(
    session: AsyncSession, organization_id: UUID, user_id: UUID, post_id: UUID, wanted: Fields
) -> None:
    owner = organization_id, user_id, post_id
    if wanted.get("deleted") is False:
        await posts.recover(session, *owner)
    if "topic" in wanted:
        await posts.change(session, *owner, {"topic": wanted["topic"]})
    if "posted" in wanted:
        mark = posts.mark_posted if wanted["posted"] else posts.mark_not_posted
        await mark(session, *owner)
    if wanted.get("deleted"):
        await posts.delete(session, *owner)


async def _apply_to_profile(
    session: AsyncSession, organization_id: UUID, user_id: UUID, wanted: Fields
) -> None:
    about_them = {name: value for name, value in wanted.items() if name in ABOUT_THEM}
    if about_them:
        await users.update_me(session, user_id, **about_them)
    rest = {name: value for name, value in wanted.items() if name not in ABOUT_THEM}
    if rest:
        await orgs.update_profile(session, organization_id, user_id, changes=rest)


async def _apply(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    page: Page,
    target_id: UUID,
    wanted: Fields,
) -> None:
    match page:
        case "post":
            await _apply_to_post(session, organization_id, user_id, target_id, wanted)
        case "profile":
            await _apply_to_profile(session, organization_id, user_id, wanted)
        case "settings":
            await orgs.require_role(session, organization_id, user_id, Role.ADMIN)
            await orgs.update_organization(session, organization_id, changes=wanted)
        case "people":
            team_id = wanted.get("team_id")
            await orgs.update_member(
                session,
                organization_id,
                actor=await orgs.get_member(session, organization_id, user_id),
                target_user_id=target_id,
                changes={**wanted, "team_id": UUID(team_id) if team_id else None}
                if "team_id" in wanted
                else wanted,
            )
        case _:
            raise AppError("CANNOT_UNDO", "This can't be undone", 409)


def _refresh(
    session: AsyncSession, organization_id: UUID, user_id: UUID, page: Page, target_id: UUID
) -> None:
    if page == "profile":
        events.tell_person(session, organization_id, user_id, "profile", target_id)
    if page in {"settings", "people"}:
        events.tell_organization(session, organization_id, "organization", target_id)


async def tell(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    key: str,
    page: Page,
    target_id: UUID,
    title: str,
    text: str,
    before: Fields | None = None,
    after: Fields | None = None,
) -> None:
    await chat.add_action(
        session,
        organization_id,
        user_id,
        key=key,
        kind="changed",
        target_id=target_id,
        before={"fields": before} if before else None,
        after={"page": page, "title": title, "text": text, "fields": after or {}},
    )
    _refresh(session, organization_id, user_id, page, target_id)


async def make(
    session: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    key: str,
    page: Page,
    target_id: UUID,
    wanted: Fields,
    title: str,
    text: str,
) -> None:
    where = organization_id, user_id, page, target_id
    old = await _read(session, *where)
    wanted = {name: value for name, value in wanted.items() if value != old[name]}
    if not wanted:
        raise AppError("NOTHING_CHANGED", "It is like that already", 409)
    await _apply(session, *where, wanted)
    await tell(
        session,
        organization_id,
        user_id,
        key=key,
        page=page,
        target_id=target_id,
        title=title,
        text=text,
        before={name: old[name] for name in wanted},
        after=wanted,
    )


async def put_back(session: AsyncSession, action: AgentAction) -> None:
    after = action.after or {}
    if action.before is None:
        raise AppError("CANNOT_UNDO", "This can't be undone", 409)
    where = action.organization_id, action.user_id, after["page"], action.target_id
    now = await _read(session, *where)
    if any(now[name] != value for name, value in after["fields"].items()):
        raise AppError("CANNOT_UNDO", "It changed since, so undoing would lose that", 409)
    await _apply(session, *where, action.before["fields"])
    _refresh(session, *where)
