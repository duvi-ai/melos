from collections.abc import Sequence
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Query, Response

from app.database import Session
from app.features.schemas import FeatureNameOut
from app.organizations.dependencies import CurrentMember
from app.posts import service as posts
from app.posts import service_drafts as drafts
from app.posts import service_versions as versions
from app.posts.schemas import (
    AnswerIn,
    HistoryEntryOut,
    HistoryOut,
    PostCreateIn,
    PostListOut,
    PostOut,
    PostPatchIn,
    PostRowOut,
    PostState,
    PostTextIn,
    PostUpdateOut,
    VersionOut,
)
from app.schemas import Data, Day
from app.search import service as search
from app.search.dependencies import CurrentQuestion
from app.users.schemas import PersonOut

router = APIRouter(tags=["posts"])


def _row(row: posts.PostRow, *, is_writing: bool, comment_count: int) -> dict[str, Any]:
    post, person, feature = row
    return {
        "id": post.id,
        "person": PersonOut.model_validate(person),
        "feature": FeatureNameOut.model_validate(feature) if feature else None,
        "topic": post.topic,
        "day": post.day,
        "state": post.state,
        "is_writing": is_writing,
        "comment_count": comment_count,
        "posted_at": post.posted_at,
        "created_at": post.created_at,
    }


async def write_rows(
    session: Session, organization_id: UUID, rows: Sequence[posts.PostRow]
) -> list[PostRowOut]:
    post_ids = [row[0].id for row in rows]
    writing = await posts.list_writing(session, organization_id, post_ids)
    counts = await posts.count_comments(session, organization_id, post_ids)
    return [
        PostRowOut(**_row(row, is_writing=row[0].id in writing, comment_count=counts[row[0].id]))
        for row in rows
    ]


def _post(opened: posts.OpenPost) -> Data[PostOut]:
    post = opened.post
    return Data(
        data=PostOut(
            **_row(
                (post, opened.person, opened.feature),
                is_writing=opened.is_writing,
                comment_count=opened.comment_count,
            ),
            angle=post.angle,
            day_reason=post.day_reason,
            question=post.question,
            version=VersionOut.model_validate(opened.version) if opened.version else None,
            updates=[PostUpdateOut.model_validate(update) for update in opened.updates],
            deleted_at=post.deleted_at,
        )
    )


@router.get("/organizations/{organization_id}/posts")
async def list_posts(
    question: CurrentQuestion,
    session: Session,
    member: CurrentMember,
    user_id: Annotated[list[UUID] | None, Query()] = None,
    team_id: UUID | None = None,
    state: PostState | Literal["deleted"] | None = None,
    from_day: Annotated[Day | None, Query(alias="from")] = None,
    to_day: Annotated[Day | None, Query(alias="to")] = None,
    offset_id: UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
) -> Data[PostListOut]:
    filters = posts.read_filters(
        member.user_id,
        user_ids=user_id,
        team_id=team_id,
        state=state,
        first_day=from_day,
        last_day=to_day,
    )
    rows, has_more, next_offset_id = await search.list_posts(
        session, member.organization_id, question, filters, offset_id=offset_id, limit=limit
    )
    return Data(
        data=PostListOut(
            posts=await write_rows(session, member.organization_id, rows),
            has_more=has_more,
            next_offset_id=next_offset_id,
        )
    )


@router.post("/organizations/{organization_id}/posts", status_code=201)
async def create_post(session: Session, member: CurrentMember, body: PostCreateIn) -> Data[PostOut]:
    return _post(
        await posts.create(
            session,
            member.organization_id,
            member.user_id,
            topic=body.topic,
            day=body.day,
            update_ids=body.update_ids,
        )
    )


@router.get("/organizations/{organization_id}/posts/{post_id}")
async def get_post(session: Session, member: CurrentMember, post_id: UUID) -> Data[PostOut]:
    return _post(await posts.get(session, member.organization_id, member.user_id, post_id))


@router.patch("/organizations/{organization_id}/posts/{post_id}")
async def change_post(
    session: Session, member: CurrentMember, post_id: UUID, body: PostPatchIn
) -> Data[PostOut]:
    return _post(
        await posts.change(
            session,
            member.organization_id,
            member.user_id,
            post_id,
            body.model_dump(exclude_unset=True),
        )
    )


@router.delete("/organizations/{organization_id}/posts/{post_id}", status_code=204)
async def delete_post(session: Session, member: CurrentMember, post_id: UUID) -> Response:
    await posts.delete(session, member.organization_id, member.user_id, post_id)
    return Response(status_code=204)


@router.put("/organizations/{organization_id}/posts/{post_id}/text")
async def save_post_text(
    session: Session, member: CurrentMember, post_id: UUID, body: PostTextIn
) -> Data[PostOut]:
    seen = body.based_on
    return _post(
        await versions.save_text(
            session,
            member.organization_id,
            member.user_id,
            post_id,
            body.text,
            based_on=versions.Seen(seen.version_id, seen.updated_at) if seen else None,
        )
    )


@router.post("/organizations/{organization_id}/posts/{post_id}/answer")
async def answer_post_question(
    session: Session, member: CurrentMember, post_id: UUID, body: AnswerIn
) -> Data[PostOut]:
    return _post(
        await drafts.answer(
            session, member.organization_id, member.user_id, post_id, text=body.text
        )
    )


@router.post("/organizations/{organization_id}/posts/{post_id}/copied", status_code=204)
async def mark_post_copied(session: Session, member: CurrentMember, post_id: UUID) -> Response:
    await posts.mark_copied(session, member.organization_id, member.user_id, post_id)
    return Response(status_code=204)


@router.post("/organizations/{organization_id}/posts/{post_id}/posted")
async def mark_post_posted(session: Session, member: CurrentMember, post_id: UUID) -> Data[PostOut]:
    return _post(await posts.mark_posted(session, member.organization_id, member.user_id, post_id))


@router.post("/organizations/{organization_id}/posts/{post_id}/not-posted")
async def mark_post_not_posted(
    session: Session, member: CurrentMember, post_id: UUID
) -> Data[PostOut]:
    return _post(
        await posts.mark_not_posted(session, member.organization_id, member.user_id, post_id)
    )


@router.post("/organizations/{organization_id}/posts/{post_id}/recover")
async def recover_post(session: Session, member: CurrentMember, post_id: UUID) -> Data[PostOut]:
    return _post(await posts.recover(session, member.organization_id, member.user_id, post_id))


@router.get("/organizations/{organization_id}/posts/{post_id}/history")
async def list_post_history(
    session: Session,
    member: CurrentMember,
    post_id: UUID,
    offset_id: UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
) -> Data[HistoryOut]:
    entries, has_more, next_offset_id = await versions.list_history(
        session,
        member.organization_id,
        member.user_id,
        post_id,
        offset_id=offset_id,
        limit=limit,
    )
    return Data(
        data=HistoryOut(
            history=[HistoryEntryOut.model_validate(entry) for entry in entries],
            has_more=has_more,
            next_offset_id=next_offset_id,
        )
    )


@router.post("/organizations/{organization_id}/posts/{post_id}/versions/{version_id}/restore")
async def restore_post_version(
    session: Session, member: CurrentMember, post_id: UUID, version_id: UUID
) -> Data[PostOut]:
    return _post(
        await versions.restore(session, member.organization_id, member.user_id, post_id, version_id)
    )
