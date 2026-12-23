import re

from src.models.website import Website


EXCLUDED_KEYWORDS = (
    "casino",
    "cassino",
    "sportsbook",
    "online betting",
    "judi online",
    "казино",
)


def qualify_website(website: Website) -> dict:
    technical = website.analysis_data.get("technical", {})
    contacts = website.analysis_data.get("contacts", {})

    text = " ".join(
        filter(
            None,
            [
                website.company_name,
                technical.get("title"),
                technical.get("meta_description"),
            ],
        )
    ).lower()

    for keyword in EXCLUDED_KEYWORDS:
        if re.search(rf"\b{re.escape(keyword)}\b", text):
            return {
                "status": "excluded",
                "reason": "outside_target_niche",
            }

    if not contacts.get("store_signals"):
        return {
            "status": "review_required",
            "reason": "insufficient_store_signals",
        }

    return {
        "status": "qualified",
        "reason": "ecommerce_signals_detected",
    }
