from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import Field

from app.schemas import Line, Out

FeatureName = Annotated[Line, Field(min_length=1, max_length=60)]


class FeatureNameOut(Out):
    id: UUID
    name: str


class FeatureOut(FeatureNameOut):
    created_at: datetime
    updated_at: datetime


class FeatureListOut(Out):
    features: list[FeatureOut]
