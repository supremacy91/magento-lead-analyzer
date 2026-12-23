from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from src.services.http_client import Page


def analyze_technical(page: Page) -> dict:
    soup = BeautifulSoup(page.html, "html.parser")

    title = soup.title.get_text(strip=True) if soup.title else None

    description = soup.select_one('meta[name="description"]')
    viewport = soup.select_one('meta[name="viewport"]')
    canonical = soup.select_one('link[rel="canonical"]')

    checks = {
        "https": urlsplit(page.url).scheme == "https",
        "title": title or None,
        "meta_description": (
            description.get("content") if description else None
        ),
        "has_viewport": bool(viewport),
        "canonical_url": (
            canonical.get("href") if canonical else None
        ),
        "h1_count": len(soup.find_all("h1")),
        "response_time_ms": page.response_time_ms,
        "html_truncated": page.truncated,
    }

    issues = []

    if not checks["https"]:
        issues.append("http_without_https")

    if page.response_time_ms > 1500:
        issues.append("slow_http_response")

    if not page.truncated:
        if not checks["title"]:
            issues.append("missing_title")

        if not checks["meta_description"]:
            issues.append("missing_meta_description")

        if not checks["has_viewport"]:
            issues.append("missing_viewport")

        if not checks["canonical_url"]:
            issues.append("missing_canonical")

        if checks["h1_count"] == 0:
            issues.append("missing_h1")

    return {
        "checks": checks,
        "issues": issues,
    }
