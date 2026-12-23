from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class LeadRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    url: str
    domain: str
    source: str
    status: str

    platform: str | None = None
    magento_version: str | None = None

    company_name: str | None = None
    contact_email: str | None = None
    contact_url: str | None = None

    http_status: int | None = None
    response_time_ms: float | None = None

    performance_score: int | None = None
    seo_score: int | None = None
    lead_score: int | None = None

    priority: str | None = None

    issues: list[str] | None = None
    analysis_data: dict[str, Any] | None = None

    created_at: datetime
    updated_at: datetime
    analyzed_at: datetime | None = None


class LeadListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[LeadRead]
