from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.session import get_session
from src.services.analysis.service import run_analysis


router = APIRouter(
    prefix="/api/analysis",
    tags=["Analysis"],
)


@router.post("/run")
async def analyze_websites(
    session: AsyncSession = Depends(get_session),
    limit: int = Query(3, ge=1, le=10),
) -> dict[str, int]:
    return await run_analysis(
        session=session,
        limit=limit,
    )
