from datetime import datetime
from uuid import UUID

from app.schemas import Out


class FeatureOut(Out):
    id: UUID
    name: str
    created_at: datetime
    updated_at: datetime


class FeatureListOut(Out):
    features: list[FeatureOut]
