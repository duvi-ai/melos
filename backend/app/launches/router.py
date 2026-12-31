from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response

from app.database import Session
from app.launches import service as launches
from app.launches import service_parts as parts
from app.launches.schemas import (
    LaunchIn,
    LaunchListOut,
    LaunchOut,
    LaunchPartIn,
    LaunchPatchIn,
    LaunchPersonIn,
)
from app.organizations.dependencies import CurrentMember, LeadMember
from app.posts.router import write_rows
from app.schemas import Data
from app.users.schemas import PersonOut

router = APIRouter(tags=["launches"])


async def _write_launches(
    session: Session, organization_id: UUID, opened: list[launches.OpenLaunch]
) -> list[LaunchOut]:
    rows = await write_rows(session, organization_id, [row for one in opened for row in one.posts])
    written = {row.id: row for row in rows}
    return [
        LaunchOut(
            id=one.launch.id,
            name=one.launch.name,
            day=one.launch.day,
            facts=one.launch.facts,
            is_planning=one.is_planning,
            has_failed=one.has_failed,
            retry_at=one.retry_at,
            considered=[PersonOut(id=user.id, name=user.name) for user in one.considered],
            posts=[written[row[0].id] for row in one.posts],
        )
        for one in opened
    ]


async def _launch(
    session: Session, organization_id: UUID, opened: launches.OpenLaunch
) -> Data[LaunchOut]:
    [written] = await _write_launches(session, organization_id, [opened])
    return Data(data=written)


@router.get("/organizations/{organization_id}/launches")
async def list_launches(
    session: Session,
    member: CurrentMember,
    offset_id: UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
) -> Data[LaunchListOut]:
    opened, has_more, next_offset_id = await launches.list_page(
        session, member.organization_id, offset_id=offset_id, limit=limit
    )
    return Data(
        data=LaunchListOut(
            launches=await _write_launches(session, member.organization_id, opened),
            has_more=has_more,
            next_offset_id=next_offset_id,
        )
    )


@router.post("/organizations/{organization_id}/launches", status_code=201)
async def create_launch(session: Session, member: LeadMember, body: LaunchIn) -> Data[LaunchOut]:
    opened = await launches.add(
        session,
        member.organization_id,
        member.user_id,
        name=body.name,
        day=body.day,
        facts=body.facts,
    )
    return await _launch(session, member.organization_id, opened)


@router.get("/organizations/{organization_id}/launches/{launch_id}")
async def get_launch(session: Session, member: CurrentMember, launch_id: UUID) -> Data[LaunchOut]:
    opened = await launches.get(session, member.organization_id, launch_id)
    return await _launch(session, member.organization_id, opened)


@router.patch("/organizations/{organization_id}/launches/{launch_id}")
async def change_launch(
    session: Session, member: LeadMember, launch_id: UUID, body: LaunchPatchIn
) -> Data[LaunchOut]:
    opened = await parts.change(
        session,
        member.organization_id,
        member.user_id,
        launch_id,
        name=body.name,
        day=body.day,
        facts=body.facts,
    )
    return await _launch(session, member.organization_id, opened)


@router.delete("/organizations/{organization_id}/launches/{launch_id}", status_code=204)
async def delete_launch(session: Session, member: LeadMember, launch_id: UUID) -> Response:
    await parts.delete(session, member.organization_id, member.user_id, launch_id)
    return Response(status_code=204)


@router.post("/organizations/{organization_id}/launches/{launch_id}/plan")
async def plan_launch_again(
    session: Session, member: LeadMember, launch_id: UUID
) -> Data[LaunchOut]:
    opened = await launches.plan_again(session, member.organization_id, launch_id)
    return await _launch(session, member.organization_id, opened)


@router.post("/organizations/{organization_id}/launches/{launch_id}/people")
async def add_launch_person(
    session: Session, member: LeadMember, launch_id: UUID, body: LaunchPersonIn
) -> Data[LaunchOut]:
    opened = await parts.add_person(
        session, member.organization_id, member.user_id, launch_id, body.user_id
    )
    return await _launch(session, member.organization_id, opened)


@router.patch("/organizations/{organization_id}/launches/{launch_id}/posts/{post_id}")
async def change_launch_part(
    session: Session, member: LeadMember, launch_id: UUID, post_id: UUID, body: LaunchPartIn
) -> Data[LaunchOut]:
    opened = await parts.change_part(
        session,
        member.organization_id,
        member.user_id,
        launch_id,
        post_id,
        topic=body.topic,
        day=body.day,
    )
    return await _launch(session, member.organization_id, opened)


@router.delete("/organizations/{organization_id}/launches/{launch_id}/posts/{post_id}")
async def leave_out_of_launch(
    session: Session, member: LeadMember, launch_id: UUID, post_id: UUID
) -> Data[LaunchOut]:
    opened = await parts.leave_out(
        session, member.organization_id, member.user_id, launch_id, post_id
    )
    return await _launch(session, member.organization_id, opened)
