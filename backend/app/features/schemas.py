from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import Field

from app.schemas import Line, Out

FeatureName = Annotated[Line, Field(min_length=1, max_length=60)]


class FeatureOut(Out):
    id: UUID
    name: str
    created_at: datetime
    updated_at: datetime


class FeatureListOut(Out):
    features: list[FeatureOut]
