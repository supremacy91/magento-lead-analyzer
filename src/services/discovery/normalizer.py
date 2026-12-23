from urllib.parse import urlsplit, urlunsplit


def normalize_website(url: str) -> tuple[str, str] | None:
    try:
        parsed = urlsplit(url.strip())

        if parsed.scheme not in ("http", "https"):
            return None

        if not parsed.hostname:
            return None

        if parsed.username or parsed.password:
            return None

        if parsed.port not in (None, 80, 443):
            return None

        hostname = parsed.hostname.lower().rstrip(".")

        if "." not in hostname:
            return None

        domain = hostname.removeprefix("www.")

        normalized_url = urlunsplit(
            (
                parsed.scheme,
                hostname,
                parsed.path or "/",
                "",
                "",
            )
        )

        return normalized_url, domain

    except ValueError:
        return None