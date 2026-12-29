from fastapi import APIRouter

from app.database import Session
from app.health import service
from app.health.schemas import Ready
from app.schemas import Data

router = APIRouter()


@router.get("/ready")
async def ready(session: Session) -> Data[Ready]:
    await service.check(session)
    return Data(data=Ready(ready=True))
