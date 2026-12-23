import asyncio
import logging
from collections import Counter

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.website import Website
from src.repositories.website import get_analyzed_websites
from src.services.contacts.finder import find_contacts


logger = logging.getLogger(__name__)

contacts_lock = asyncio.Lock()


async def process_contacts(
    website: Website,
    semaphore: asyncio.Semaphore,
) -> str:
    async with semaphore:
        try:
            contacts = await find_contacts(website.url)

            website.company_name = contacts["company_name"]
            website.contact_email = contacts["contact_email"]
            website.contact_url = contacts["contact_url"]

            if website.contact_email:
                result = "email_found"
            elif website.contact_url:
                result = "contact_page_found"
            else:
                result = "not_found"

            website.analysis_data = {
                **website.analysis_data,
                "contacts": {
                    "status": result,
                    "email_source": contacts["email_source"],
                    "store_signals": contacts["store_signals"],
                },
            }

        except (httpx.HTTPError, OSError, ValueError, TimeoutError) as exc:
            logger.warning(
                "Contact search failed for %s: %s",
                website.domain,
                type(exc).__name__,
            )

            result = "error"

            website.analysis_data = {
                **website.analysis_data,
                "contacts": {
                    "status": result,
                    "error": type(exc).__name__,
                },
            }

        website.status = "contact_checked"

        return result


async def run_contact_search(
    session: AsyncSession,
    limit: int = 10,
) -> dict[str, int]:
    async with contacts_lock:
        websites = await get_analyzed_websites(session, limit)

        semaphore = asyncio.Semaphore(3)

        results = await asyncio.gather(
            *[
                process_contacts(website, semaphore)
                for website in websites
            ]
        )

        await session.commit()

        counts = Counter(results)

        return {
            "processed": len(websites),
            "emails_found": counts["email_found"],
            "contact_pages_found": counts["contact_page_found"],
            "not_found": counts["not_found"],
            "errors": counts["error"],
        }
