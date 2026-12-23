from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.session import get_session
from src.services.scoring.service import run_scoring


router = APIRouter(
    prefix="/api/scoring",
    tags=["Scoring"],
)


@router.post("/run")
async def score_websites(
    session: AsyncSession = Depends(get_session),
    limit: int = Query(100, ge=1, le=500),
) -> dict[str, int]:
    return await run_scoring(
        session=session,
        limit=limit,
    )
