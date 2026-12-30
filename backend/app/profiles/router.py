from uuid import UUID

from fastapi import APIRouter, Response

from app.database import Session
from app.organizations import service as orgs
from app.organizations.dependencies import CurrentMember
from app.profiles import service as profiles
from app.profiles.schemas import (
    ProfileOut,
    ProfilePatchIn,
    VoiceSampleIn,
    VoiceSampleListOut,
    VoiceSampleOut,
)
from app.schemas import Data

router = APIRouter(tags=["profiles"])


@router.get("/organizations/{organization_id}/profile")
async def get_profile(member: CurrentMember) -> Data[ProfileOut]:
    return Data(data=ProfileOut.model_validate(member))


@router.patch("/organizations/{organization_id}/profile")
async def patch_profile(
    session: Session, member: CurrentMember, body: ProfilePatchIn
) -> Data[ProfileOut]:
    updated = await orgs.update_profile(
        session,
        member.organization_id,
        member.user_id,
        changes=body.model_dump(exclude_unset=True),
    )
    return Data(data=ProfileOut.model_validate(updated))


@router.get("/organizations/{organization_id}/voice-samples")
async def list_samples(session: Session, member: CurrentMember) -> Data[VoiceSampleListOut]:
    rows = await profiles.list_samples(session, member.organization_id, member.user_id)
    return Data(
        data=VoiceSampleListOut(voice_samples=[VoiceSampleOut.model_validate(row) for row in rows])
    )


@router.post("/organizations/{organization_id}/voice-samples", status_code=201)
async def create_sample(
    session: Session, member: CurrentMember, body: VoiceSampleIn
) -> Data[VoiceSampleOut]:
    sample = await profiles.add_sample(session, member.organization_id, member.user_id, body.text)
    return Data(data=VoiceSampleOut.model_validate(sample))


@router.patch("/organizations/{organization_id}/voice-samples/{sample_id}")
async def patch_sample(
    session: Session, member: CurrentMember, sample_id: UUID, body: VoiceSampleIn
) -> Data[VoiceSampleOut]:
    sample = await profiles.update_sample(
        session, member.organization_id, member.user_id, sample_id, body.text
    )
    return Data(data=VoiceSampleOut.model_validate(sample))


@router.delete("/organizations/{organization_id}/voice-samples/{sample_id}", status_code=204)
async def delete_sample(session: Session, member: CurrentMember, sample_id: UUID) -> Response:
    await profiles.delete_sample(session, member.organization_id, member.user_id, sample_id)
    return Response(status_code=204)
