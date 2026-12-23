from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.session import get_session
from src.models.website import Website
from src.repositories.website import (
    count_leads,
    get_lead_by_id,
    get_leads,
    get_website_statistics,
)
from src.schemas.lead import LeadListResponse, LeadRead
from src.services.leads.exporter import export_leads_to_csv


router = APIRouter(
    prefix="/api/leads",
    tags=["Leads"],
)


def serialize_lead(website: Website) -> LeadRead:
    scoring = (
        website.analysis_data or {}
    ).get("scoring", {})

    return LeadRead.model_validate(website).model_copy(
        update={"priority": scoring.get("priority")}
    )


@router.get("", response_model=LeadListResponse)
async def list_leads(
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    min_score: int = Query(0, ge=0, le=100),
    magento_version: Literal["1", "2"] | None = None,
    priority: Literal["hot", "warm", "cold"] | None = None,
    has_email: bool | None = None,
    session: AsyncSession = Depends(get_session),
):
    filters = {
        "min_score": min_score,
        "magento_version": magento_version,
        "priority": priority,
        "has_email": has_email,
    }

    websites = await get_leads(
        session,
        limit=limit,
        offset=offset,
        **filters,
    )

    total = await count_leads(
        session,
        **filters,
    )

    return LeadListResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=[
            serialize_lead(website)
            for website in websites
        ],
    )


@router.get("/stats")
async def lead_statistics(
    session: AsyncSession = Depends(get_session),
):
    statistics = await get_website_statistics(session)

    return {
        "total_websites": sum(statistics.values()),
        "total_leads": statistics.get("scored", 0),
        "statuses": statistics,
    }


@router.get("/export", response_class=Response)
async def export_leads(
    limit: int = Query(1000, ge=1, le=5000),
    min_score: int = Query(0, ge=0, le=100),
    magento_version: Literal["1", "2"] | None = None,
    priority: Literal["hot", "warm", "cold"] | None = None,
    has_email: bool | None = None,
    session: AsyncSession = Depends(get_session),
):
    websites = await get_leads(
        session,
        limit=limit,
        min_score=min_score,
        magento_version=magento_version,
        priority=priority,
        has_email=has_email,
    )

    csv_data = export_leads_to_csv(websites)

    return Response(
        content=csv_data.encode("utf-8-sig"),
        media_type="text/csv",
        headers={
            "Content-Disposition":
                'attachment; filename="magento_leads.csv"'
        },
    )


@router.get("/{lead_id}", response_model=LeadRead)
async def retrieve_lead(
    lead_id: int,
    session: AsyncSession = Depends(get_session),
):
    website = await get_lead_by_id(session, lead_id)

    if website is None:
        raise HTTPException(
            status_code=404,
            detail="Lead not found",
        )

    return serialize_lead(website)
