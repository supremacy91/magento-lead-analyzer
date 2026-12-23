import asyncio
import logging
from collections import Counter
from datetime import datetime, timezone

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.website import Website
from src.repositories.website import get_detected_websites
from src.services.analysis.pagespeed import analyze_pagespeed
from src.services.analysis.technical import analyze_technical
from src.services.http_client import fetch_page


logger = logging.getLogger(__name__)

analysis_lock = asyncio.Lock()


async def analyze_website(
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
                return "error"

            technical = analyze_technical(page)
            issues = technical["issues"]

            analysis_data = {
                **website.analysis_data,
                "technical": technical["checks"],
            }

            partial = False

            try:
                pagespeed = await analyze_pagespeed(page.url)

                website.performance_score = (
                    pagespeed["performance_score"]
                )
                website.seo_score = pagespeed["seo_score"]

                analysis_data["pagespeed"] = pagespeed

                if (
                    website.performance_score is not None
                    and website.performance_score < 50
                ):
                    issues.append("low_mobile_performance")

                if (
                    website.seo_score is not None
                    and website.seo_score < 90
                ):
                    issues.append("low_seo_score")

                partial = (
                    website.performance_score is None
                    or website.seo_score is None
                )

                analysis_data["pagespeed_status"] = (
                    "partial" if partial else "success"
                )

            except (httpx.HTTPError, ValueError, TimeoutError) as exc:
                logger.warning(
                    "PageSpeed failed for %s: %s",
                    website.domain,
                    type(exc).__name__,
                )

                analysis_data["pagespeed_status"] = "unavailable"
                analysis_data["pagespeed_error"] = type(exc).__name__

                partial = True

            website.issues = issues
            website.analysis_data = analysis_data
            website.analyzed_at = datetime.now(timezone.utc)
            website.status = "analyzed"

            return "partial" if partial else "analyzed"

        except (httpx.HTTPError, OSError, ValueError, TimeoutError) as exc:
            logger.warning(
                "Analysis failed for %s: %s",
                website.domain,
                type(exc).__name__,
            )

            website.status = "error"
            website.issues = [type(exc).__name__]

            return "error"


async def run_analysis(
    session: AsyncSession,
    limit: int = 3,
) -> dict[str, int]:
    async with analysis_lock:
        websites = await get_detected_websites(session, limit)

        semaphore = asyncio.Semaphore(2)

        results = await asyncio.gather(
            *[
                analyze_website(website, semaphore)
                for website in websites
            ]
        )

        await session.commit()

        counts = Counter(results)

        return {
            "processed": len(websites),
            "analyzed": counts["analyzed"],
            "partial": counts["partial"],
            "errors": counts["error"],
        }
