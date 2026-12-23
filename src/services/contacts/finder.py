import re
from urllib.parse import unquote, urljoin, urlsplit

import httpx
from bs4 import BeautifulSoup

from src.services.http_client import fetch_page


EMAIL_PATTERN = re.compile(
    r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
)

CORPORATE_PREFIXES = (
    "info",
    "sales",
    "contact",
    "hello",
    "office",
    "support",
    "service",
    "enquiries",
    "kontakt",
    "customerservice",
)

CONTACT_KEYWORDS = (
    "contact",
    "kontakt",
    "contatti",
    "contacto",
    "контакт",
    "impressum",
)


def get_domain(url: str) -> str:
    hostname = urlsplit(url).hostname or ""
    return hostname.lower().removeprefix("www.")


def extract_company_name(soup: BeautifulSoup) -> str | None:
    for selector in (
        'meta[property="og:site_name"]',
        'meta[name="application-name"]',
    ):
        element = soup.select_one(selector)

        if element and element.get("content"):
            return element["content"].strip()[:255]

    return None


def extract_email(
    soup: BeautifulSoup,
    domain: str,
) -> str | None:
    candidates = set(
        EMAIL_PATTERN.findall(soup.get_text(" ", strip=True))
    )

    for link in soup.select('a[href^="mailto:"]'):
        href = unquote(link["href"])
        candidates.update(
            EMAIL_PATTERN.findall(href.split("?")[0])
        )

    emails = []

    for email in candidates:
        email = email.lower()
        local, host = email.rsplit("@", 1)

        normalized_local = re.sub(r"[._-]", "", local)

        if normalized_local not in CORPORATE_PREFIXES:
            continue

        if host != domain and not host.endswith("." + domain):
            continue

        if len(email) <= 320:
            emails.append(email)

    return min(emails) if emails else None


def extract_contact_url(
    soup: BeautifulSoup,
    base_url: str,
) -> str | None:
    domain = get_domain(base_url)

    for link in soup.find_all("a", href=True):
        url = urljoin(base_url, link["href"])

        if urlsplit(url).scheme not in ("http", "https"):
            continue

        if get_domain(url) != domain:
            continue

        text = link.get_text(" ", strip=True).lower()
        path = unquote(urlsplit(url).path).lower()

        if any(
            keyword in text or keyword in path
            for keyword in CONTACT_KEYWORDS
        ):
            return url

    return None


async def find_contacts(url: str) -> dict:
    page = await fetch_page(url)

    if page.status_code != 200:
        raise ValueError(f"HTTP {page.status_code}")

    soup = BeautifulSoup(page.html, "html.parser")
    domain = get_domain(page.url)

    company_name = extract_company_name(soup)
    email = extract_email(soup, domain)
    contact_url = extract_contact_url(soup, page.url)
    email_source = page.url if email else None

    if not email and contact_url:
        try:
            contact_page = await fetch_page(contact_url)

            if (
                contact_page.status_code == 200
                and get_domain(contact_page.url) == domain
            ):
                contact_soup = BeautifulSoup(
                    contact_page.html,
                    "html.parser",
                )

                email = extract_email(contact_soup, domain)

                if email:
                    email_source = contact_page.url

        except (httpx.HTTPError, OSError, ValueError, TimeoutError):
            pass

    return {
        "company_name": company_name,
        "contact_email": email,
        "contact_url": contact_url,
        "email_source": email_source,
        "store_signals": extract_store_signals(soup),
    }


def extract_store_signals(soup: BeautifulSoup) -> list[str]:
    signals = []

    if soup.select_one('[itemtype*="schema.org/Product"]'):
        signals.append("product_schema")

    if soup.select_one('meta[property="og:type"][content="product"]'):
        signals.append("product_metadata")

    if soup.select_one(
        '[data-role="tocart-form"], .action.tocart'
    ):
        signals.append("add_to_cart")

    for link in soup.find_all("a", href=True):
        href = link["href"].lower()

        if any(
            marker in href
            for marker in (
                "/checkout/cart",
                "/catalog/product",
                "/shopping-cart",
            )
        ):
            signals.append("catalog_or_cart")
            break

    return signals