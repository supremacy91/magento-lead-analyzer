import asyncio
from collections import Counter

from sqlalchemy.ext.asyncio import AsyncSession

from src.repositories.website import get_contact_checked_websites
from src.services.scoring.calculator import calculate_lead_score
from src.services.scoring.qualification import qualify_website


scoring_lock = asyncio.Lock()


async def run_scoring(
    session: AsyncSession,
    limit: int = 100,
) -> dict[str, int]:
    async with scoring_lock:
        websites = await get_contact_checked_websites(
            session,
            limit,
        )

        counts = Counter()

        for website in websites:
            qualification = qualify_website(website)

            website.analysis_data = {
                **website.analysis_data,
                "qualification": qualification,
            }

            if qualification["status"] != "qualified":
                website.status = qualification["status"]
                website.lead_score = None
                counts[website.status] += 1
                continue

            result = calculate_lead_score(website)

            website.lead_score = result["score"]
            website.status = "scored"

            website.analysis_data = {
                **website.analysis_data,
                "scoring": result,
            }

            counts[result["priority"]] += 1
            counts["scored"] += 1

        await session.commit()

        return {
            "processed": len(websites),
            "scored": counts["scored"],
            "excluded": counts["excluded"],
            "review_required": counts["review_required"],
            "hot": counts["hot"],
            "warm": counts["warm"],
            "cold": counts["cold"],
        }
