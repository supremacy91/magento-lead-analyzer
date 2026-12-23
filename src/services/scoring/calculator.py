from src.models.website import Website


TECHNICAL_WEIGHTS = {
    "http_without_https": 10,
    "slow_http_response": 5,
    "missing_title": 5,
    "missing_meta_description": 5,
    "missing_viewport": 5,
    "missing_canonical": 2,
    "missing_h1": 2,
}


def calculate_lead_score(website: Website) -> dict:
    version_points = 0
    performance_points = 0
    seo_points = 0

    if website.magento_version == "1":
        version_points = 30

    if website.performance_score is not None:
        if website.performance_score < 50:
            performance_points = 35
        elif website.performance_score < 90:
            performance_points = 20

    if website.seo_score is not None:
        if website.seo_score < 70:
            seo_points = 15
        elif website.seo_score < 90:
            seo_points = 8

    technical_points = min(
        sum(
            TECHNICAL_WEIGHTS.get(issue, 0)
            for issue in set(website.issues)
        ),
        20,
    )

    score = (
        version_points
        + performance_points
        + seo_points
        + technical_points
    )

    if score >= 70:
        priority = "hot"
    elif score >= 40:
        priority = "warm"
    else:
        priority = "cold"

    incomplete = (
        website.performance_score is None
        or website.seo_score is None
        or website.magento_version is None
    )

    return {
        "score": score,
        "priority": priority,
        "incomplete": incomplete,
        "breakdown": {
            "magento_version": version_points,
            "performance": performance_points,
            "seo": seo_points,
            "technical": technical_points,
        },
    }
