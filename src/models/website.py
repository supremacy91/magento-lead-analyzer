from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.database.base import Base


class Website(Base):
    __tablename__ = "websites"

    id: Mapped[int] = mapped_column(primary_key=True)

    url: Mapped[str] = mapped_column(Text)
    domain: Mapped[str] = mapped_column(
        String(253), unique=True, index=True
    )

    source: Mapped[str] = mapped_column(
        String(50), default="http_archive"
    )
    status: Mapped[str] = mapped_column(
        String(30), default="pending", index=True
    )

    platform: Mapped[str | None] = mapped_column(String(50))
    magento_version: Mapped[str | None] = mapped_column(String(30))

    company_name: Mapped[str | None] = mapped_column(String(255))
    contact_email: Mapped[str | None] = mapped_column(String(320))
    contact_url: Mapped[str | None] = mapped_column(Text)

    http_status: Mapped[int | None] = mapped_column(Integer)
    response_time_ms: Mapped[float | None] = mapped_column(Float)

    performance_score: Mapped[int | None] = mapped_column(Integer)
    seo_score: Mapped[int | None] = mapped_column(Integer)
    lead_score: Mapped[int | None] = mapped_column(Integer, index=True)

    issues: Mapped[list[str]] = mapped_column(JSONB, default=list)
    analysis_data: Mapped[dict] = mapped_column(JSONB, default=dict)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    analyzed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
