import asyncio
import logging
from collections import Counter

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.website import Website
from src.repositories.website import get_pending_websites
from src.services.detection.detector import detect_magento
from src.services.http_client import fetch_page


logger = logging.getLogger(__name__)

detection_lock = asyncio.Lock()


async def process_website(
    website: Website,
    semaphore: asyncio.Semaphore,
) -> str:
    async with semaphore:
        try:
            page = await fetch_page(website.url)

            website.http_status = page.status_code
            website.response_time_ms = page.response_time_ms

            if page.status_code != 200:
                website.status = "error"
                website.issues = [f"HTTP {page.status_code}"]
                return website.status

            result = detect_magento(page)

            website.platform = result["platform"]
            website.magento_version = result["magento_version"]

            website.analysis_data = {
                **website.analysis_data,
                "detection_signals": result["signals"],
                "final_url": page.url,
                "html_truncated": page.truncated,
            }

            website.status = (
                "detected"
                if result["platform"]
                else "unconfirmed"
            )

        except (httpx.HTTPError, TimeoutError, OSError, ValueError) as exc:
            logger.warning(
                "Detection failed for %s: %s",
                website.domain,
                type(exc).__name__,
            )

            website.status = "error"
            website.issues = [type(exc).__name__]

        return website.status


async def run_detection(
    session: AsyncSession,
    limit: int = 20,
) -> dict[str, int]:
    async with detection_lock:
        websites = await get_pending_websites(session, limit)

        semaphore = asyncio.Semaphore(5)

        results = await asyncio.gather(
            *[
                process_website(website, semaphore)
                for website in websites
            ]
        )

        await session.commit()

        counts = Counter(results)

        return {
            "processed": len(websites),
            "detected": counts["detected"],
            "unconfirmed": counts["unconfirmed"],
            "errors": counts["error"],
        }
