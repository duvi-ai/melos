from fastapi import APIRouter

from app.database import Session
from app.features import service as features
from app.features.schemas import FeatureListOut, FeatureOut
from app.organizations.dependencies import CurrentMember
from app.schemas import Data

router = APIRouter(tags=["features"])


@router.get("/organizations/{organization_id}/features")
async def list_features(
    session: Session,
    member: CurrentMember,
) -> Data[FeatureListOut]:
    rows = await features.list_recent(session, member.organization_id)
    return Data(data=FeatureListOut(features=[FeatureOut.model_validate(row) for row in rows]))
