from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.session import get_session
from src.services.contacts.service import run_contact_search


router = APIRouter(
    prefix="/api/contacts",
    tags=["Contacts"],
)


@router.post("/run")
async def search_contacts(
    session: AsyncSession = Depends(get_session),
    limit: int = Query(10, ge=1, le=50),
) -> dict[str, int]:
    return await run_contact_search(
        session=session,
        limit=limit,
    )
