import asyncio

from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.repositories.website import (
    get_existing_domains,
    save_websites,
)
from src.services.discovery.bigquery import (
    fetch_magento_websites,
)
from src.services.discovery.normalizer import (
    normalize_website,
)


async def discover_websites(
    session: AsyncSession,
    limit: int | None = None,
) -> dict[str, int]:
    if limit is None:
        limit = settings.discovery_batch_size

    urls = await asyncio.to_thread(
        fetch_magento_websites
    )

    existing_domains = await get_existing_domains(session)
    new_websites = []

    for url in urls:
        normalized = normalize_website(url)

        if normalized is None:
            continue

        normalized_url, domain = normalized

        if domain in existing_domains:
            continue

        new_websites.append({
            "url": normalized_url,
            "domain": domain,
            "source": "http_archive",
            "status": "pending",
            "issues": [],
            "analysis_data": {},
        })

        existing_domains.add(domain)

        if len(new_websites) >= limit:
            break

    inserted = await save_websites(
        session,
        new_websites,
    )

    return {
        "discovered": len(urls),
        "selected": len(new_websites),
        "inserted": inserted,
    }
