import asyncio

import httpx

from src.config import settings


PAGESPEED_URL = (
    "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
)


def get_score(categories: dict, name: str) -> int | None:
    score = categories.get(name, {}).get("score")

    if score is None:
        return None

    return round(score * 100)


async def analyze_pagespeed(url: str) -> dict:
    params = [
        ("url", url),
        ("strategy", "mobile"),
        ("category", "performance"),
        ("category", "seo"),
    ]

    if settings.pagespeed_api_key:
        params.append(("key", settings.pagespeed_api_key))

    async with asyncio.timeout(150):
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.get(
                PAGESPEED_URL,
                params=params,
            )
            response.raise_for_status()
            data = response.json()

    lighthouse = data.get("lighthouseResult", {})
    runtime_error = lighthouse.get("runtimeError", {})

    if (
        not lighthouse
        or runtime_error.get("code") not in (None, "NO_ERROR")
    ):
        raise ValueError("Lighthouse analysis failed")

    categories = lighthouse.get("categories", {})
    audits = lighthouse.get("audits", {})

    metric_names = {
        "lcp_ms": "largest-contentful-paint",
        "fcp_ms": "first-contentful-paint",
        "cls": "cumulative-layout-shift",
        "tbt_ms": "total-blocking-time",
    }

    metrics = {
        name: audits.get(audit, {}).get("numericValue")
        for name, audit in metric_names.items()
    }

    return {
        "performance_score": get_score(categories, "performance"),
        "seo_score": get_score(categories, "seo"),
        "metrics": metrics,
    }
