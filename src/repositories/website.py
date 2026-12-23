from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.website import Website


async def get_existing_domains(
    session: AsyncSession,
) -> set[str]:
    result = await session.scalars(
        select(Website.domain)
    )

    return set(result.all())


async def save_websites(
    session: AsyncSession,
    websites: list[dict],
) -> int:
    if not websites:
        return 0

    statement = (
        insert(Website)
        .values(websites)
        .on_conflict_do_nothing(
            index_elements=[Website.domain]
        )
        .returning(Website.id)
    )

    result = await session.execute(statement)
    inserted_ids = result.scalars().all()

    await session.commit()

    return len(inserted_ids)


async def get_pending_websites(
    session: AsyncSession,
    limit: int,
) -> list[Website]:
    result = await session.scalars(
        select(Website)
        .where(Website.status == "pending")
        .order_by(Website.id)
        .limit(limit)
    )

    return list(result.all())


async def get_detected_websites(
    session: AsyncSession,
    limit: int,
) -> list[Website]:
    result = await session.scalars(
        select(Website)
        .where(Website.status == "detected")
        .order_by(Website.id)
        .limit(limit)
    )

    return list(result.all())


async def get_analyzed_websites(
    session: AsyncSession,
    limit: int,
) -> list[Website]:
    result = await session.scalars(
        select(Website)
        .where(Website.status == "analyzed")
        .order_by(Website.id)
        .limit(limit)
    )

    return list(result.all())


async def get_contact_checked_websites(
    session: AsyncSession,
    limit: int,
) -> list[Website]:
    result = await session.scalars(
        select(Website)
        .where(Website.status == "contact_checked")
        .order_by(Website.id)
        .limit(limit)
    )

    return list(result.all())


def build_lead_filters(
    min_score: int = 0,
    magento_version: str | None = None,
    priority: str | None = None,
    has_email: bool | None = None,
):
    filters = [
        Website.status == "scored",
        Website.lead_score >= min_score,
    ]

    if magento_version is not None:
        filters.append(
            Website.magento_version == magento_version
        )

    if priority is not None:
        filters.append(
            Website.analysis_data["scoring"]["priority"]
            .as_string() == priority
        )

    if has_email is True:
        filters.append(
            Website.contact_email.is_not(None)
        )

    elif has_email is False:
        filters.append(
            Website.contact_email.is_(None)
        )

    return filters


async def get_leads(
    session: AsyncSession,
    limit: int = 100,
    offset: int = 0,
    min_score: int = 0,
    magento_version: str | None = None,
    priority: str | None = None,
    has_email: bool | None = None,
) -> list[Website]:
    filters = build_lead_filters(
        min_score=min_score,
        magento_version=magento_version,
        priority=priority,
        has_email=has_email,
    )

    stmt = (
        select(Website)
        .where(*filters)
        .order_by(
            Website.lead_score.desc(),
            Website.id.asc(),
        )
        .limit(limit)
        .offset(offset)
    )

    result = await session.scalars(stmt)

    return list(result.all())


async def count_leads(
    session: AsyncSession,
    min_score: int = 0,
    magento_version: str | None = None,
    priority: str | None = None,
    has_email: bool | None = None,
) -> int:
    filters = build_lead_filters(
        min_score=min_score,
        magento_version=magento_version,
        priority=priority,
        has_email=has_email,
    )

    stmt = (
        select(func.count(Website.id))
        .where(*filters)
    )

    return await session.scalar(stmt) or 0


async def get_lead_by_id(
    session: AsyncSession,
    lead_id: int,
) -> Website | None:
    stmt = select(Website).where(
        Website.id == lead_id,
        Website.status == "scored",
    )

    return await session.scalar(stmt)


async def get_website_statistics(
    session: AsyncSession,
) -> dict[str, int]:
    stmt = (
        select(
            Website.status,
            func.count(Website.id),
        )
        .group_by(Website.status)
    )

    result = await session.execute(stmt)

    return dict(result.all())
