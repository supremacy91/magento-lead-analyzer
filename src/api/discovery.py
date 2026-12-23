from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.session import get_session
from src.services.discovery.service import discover_websites


router = APIRouter(
    prefix="/api/discovery",
    tags=["Discovery"],
)


@router.post("/run")
async def run_discovery(
    session: AsyncSession = Depends(get_session),
    limit: int = Query(100, ge=1, le=500),
):
    return await discover_websites(
        session=session,
        limit=limit,
    )
