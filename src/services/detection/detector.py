from src.services.http_client import Page


MAGENTO_1_MARKERS = (
    "/skin/frontend/",
    "/js/varien/",
    "mage.cookies",
    "varienform",
    "/js/mage/",
)

MAGENTO_2_MARKERS = (
    "data-mage-init",
    "text/x-magento-init",
    "magento_ui",
    "magento_customer",
    "magento_checkout",
    "mage/requirejs",
)

MAGENTO_HEADERS = (
    "x-magento-cache-debug",
    "x-magento-tags",
)


def detect_magento(page: Page) -> dict:
    html = page.html.lower()

    m1_matches = [
        marker
        for marker in MAGENTO_1_MARKERS
        if marker in html
    ]

    m2_matches = [
        marker
        for marker in MAGENTO_2_MARKERS
        if marker in html
    ]

    header_matches = [
        header
        for header in MAGENTO_HEADERS
        if header in page.headers
    ]

    signals = m1_matches + m2_matches + header_matches

    version = None

    if m2_matches and not m1_matches:
        version = "2"
    elif m1_matches and not m2_matches:
        version = "1"

    return {
        "platform": "magento" if signals else None,
        "magento_version": version,
        "signals": signals,
    }
