import asyncio
import ipaddress
import socket
from dataclasses import dataclass
from time import perf_counter
from urllib.robotparser import RobotFileParser

import httpx


USER_AGENT = "MagentoLeadAnalyzer/0.1"
MAX_BYTES = 1_500_000
MAX_REDIRECTS = 3


@dataclass
class Page:
    url: str
    status_code: int
    headers: httpx.Headers
    html: str
    response_time_ms: float
    truncated: bool


async def resolve_public_ip(url: httpx.URL) -> str:
    if (
        url.scheme not in ("http", "https")
        or not url.host
        or url.username
        or url.password
        or url.port not in (None, 80, 443)
    ):
        raise ValueError("Invalid URL")

    addresses = await asyncio.get_running_loop().getaddrinfo(
        url.host,
        url.port or (443 if url.scheme == "https" else 80),
        family=socket.AF_INET,
        type=socket.SOCK_STREAM,
    )

    ips = [address[4][0] for address in addresses]

    if not ips or any(
        not ipaddress.ip_address(ip).is_global
        or ipaddress.ip_address(ip).is_multicast
        for ip in ips
    ):
        raise ValueError("Non-public address")

    return ips[0]


async def request_once(
    client: httpx.AsyncClient,
    url: httpx.URL,
) -> Page:
    ip = await resolve_public_ip(url)
    hostname = url.raw_host.decode("ascii")

    started = perf_counter()
    body = bytearray()
    truncated = False

    async with client.stream(
        "GET",
        url.copy_with(host=ip),
        headers={"Host": url.netloc.decode("ascii")},
        extensions={"sni_hostname": hostname},
    ) as response:
        elapsed = (perf_counter() - started) * 1000

        async for chunk in response.aiter_bytes():
            remaining = MAX_BYTES - len(body)

            if len(chunk) > remaining:
                body.extend(chunk[:remaining])
                truncated = True
                break

            body.extend(chunk)

        return Page(
            url=str(url),
            status_code=response.status_code,
            headers=response.headers,
            html=body.decode(
                response.encoding or "utf-8",
                errors="replace",
            ),
            response_time_ms=round(elapsed, 2),
            truncated=truncated,
        )


async def check_robots(
    client: httpx.AsyncClient,
    url: httpx.URL,
) -> None:
    robots_url = url.copy_with(
        path="/robots.txt",
        query=None,
        fragment=None,
    )

    for _ in range(MAX_REDIRECTS + 1):
        page = await request_once(client, robots_url)

        location = page.headers.get("location")

        if 300 <= page.status_code < 400 and location:
            robots_url = robots_url.join(location)
            continue

        if page.status_code in (404, 410):
            return

        if page.status_code != 200 or page.truncated:
            raise ValueError("Unable to verify robots.txt")

        parser = RobotFileParser()
        parser.parse(page.html.splitlines())

        if not parser.can_fetch(USER_AGENT, str(url)):
            raise ValueError("Blocked by robots.txt")

        return

    raise ValueError("Too many robots.txt redirects")


async def fetch_page(url: str) -> Page:
    async with asyncio.timeout(30):
        async with httpx.AsyncClient(
            timeout=10,
            trust_env=False,
            follow_redirects=False,
            headers={"User-Agent": USER_AGENT},
            limits=httpx.Limits(max_keepalive_connections=0),
        ) as client:
            current_url = httpx.URL(url)

            for _ in range(MAX_REDIRECTS + 1):
                await check_robots(client, current_url)

                page = await request_once(client, current_url)

                location = page.headers.get("location")

                if 300 <= page.status_code < 400 and location:
                    current_url = current_url.join(location)
                    continue

                return page

    raise ValueError("Too many redirects")
