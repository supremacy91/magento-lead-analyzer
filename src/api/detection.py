from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.session import get_session
from src.services.detection.service import run_detection


router = APIRouter(
    prefix="/api/detection",
    tags=["Detection"],
)


@router.post("/run")
async def detect_websites(
    session: AsyncSession = Depends(get_session),
    limit: int = Query(20, ge=1, le=100),
) -> dict[str, int]:
    return await run_detection(
        session=session,
        limit=limit,
    )
