import asyncio
import ipaddress
import socket
from dataclasses import dataclass
from urllib.parse import urljoin, urlparse

import httpx

TIMEOUT_SECONDS = 10.0
MAX_BYTES = 2 * 1024 * 1024
MAX_REDIRECTS = 3
REDIRECT_STATUSES = {301, 302, 303, 307, 308}


class WebFetchError(Exception):
    pass


@dataclass(frozen=True)
class FetchedPage:
    url: str
    status_code: int
    content_type: str
    body: bytes


def _is_public_ip(raw_ip: str) -> bool:
    try:
        address = ipaddress.ip_address(raw_ip)
    except ValueError:
        return False
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped is not None:
        address = address.ipv4_mapped
    return address.is_global


def validate_public_https_url(url: str) -> tuple[str, str]:
    parsed = urlparse(url)
    if parsed.scheme != "https":
        raise WebFetchError("Only https addresses are allowed")
    if parsed.username is not None or parsed.password is not None:
        raise WebFetchError("Addresses with credentials are not allowed")
    if parsed.port not in (None, 443):
        raise WebFetchError("Only port 443 is allowed")
    hostname = parsed.hostname
    if not hostname:
        raise WebFetchError("Address is missing a host")
    try:
        ip_literal = ipaddress.ip_address(hostname)
    except ValueError:
        return hostname, parsed._replace(fragment="").geturl()
    if not _is_public_ip(str(ip_literal)):
        raise WebFetchError("Address is not public")
    return hostname, parsed._replace(fragment="").geturl()


def _resolve_public_ips(hostname: str) -> list[str]:
    try:
        infos = socket.getaddrinfo(hostname, 443, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise WebFetchError("Unable to resolve host") from exc
    if not infos:
        raise WebFetchError("Unable to resolve host")
    ips: list[str] = []
    for info in infos:
        sockaddr = info[4]
        raw_ip = str(sockaddr[0]).split("%", 1)[0]
        if not _is_public_ip(raw_ip):
            raise WebFetchError("Host points to a non-public address")
        if raw_ip not in ips:
            ips.append(raw_ip)
    return ips


def _build_pinned_request_url(clean_url: str, ip_address_str: str) -> tuple[str, str]:
    parsed = urlparse(clean_url)
    hostname = parsed.hostname or ""
    ip_host = f"[{ip_address_str}]" if ":" in ip_address_str else ip_address_str
    netloc = f"{ip_host}:443"
    pinned = parsed._replace(netloc=netloc).geturl()
    sni_hostname = hostname.encode("idna").decode("ascii")
    return pinned, sni_hostname


async def _read_bounded(response: httpx.Response, max_bytes: int) -> bytes:
    content_length = response.headers.get("content-length")
    if content_length is not None:
        try:
            if int(content_length) > max_bytes:
                raise WebFetchError("Response exceeds maximum size")
        except ValueError:
            pass
    chunks: list[bytes] = []
    total = 0
    async for chunk in response.aiter_bytes():
        total += len(chunk)
        if total > max_bytes:
            raise WebFetchError("Response exceeds maximum size")
        chunks.append(chunk)
    return b"".join(chunks)


async def fetch_https(
    url: str,
    *,
    accept: str = "application/json, text/html;q=0.9, */*;q=0.8",
    timeout_seconds: float = TIMEOUT_SECONDS,
    max_bytes: int = MAX_BYTES,
    max_redirects: int = MAX_REDIRECTS,
) -> FetchedPage:
    current_url = url
    try:
        async with asyncio.timeout(timeout_seconds):
            for hop in range(max_redirects + 1):
                hostname, clean_url = validate_public_https_url(current_url)
                ips = await asyncio.to_thread(_resolve_public_ips, hostname)
                pinned_url, sni_hostname = _build_pinned_request_url(clean_url, ips[0])
                headers = {
                    "Host": sni_hostname,
                    "Accept": accept,
                    "User-Agent": "Melos/1.0",
                }
                async with (
                    httpx.AsyncClient(
                        verify=True,
                        follow_redirects=False,
                        timeout=timeout_seconds,
                    ) as client,
                    client.stream(
                        "GET",
                        pinned_url,
                        headers=headers,
                        extensions={"sni_hostname": sni_hostname},
                    ) as response,
                ):
                    if response.status_code in REDIRECT_STATUSES:
                        if hop >= max_redirects:
                            raise WebFetchError("Too many redirects")
                        location = response.headers.get("location")
                        if not location:
                            raise WebFetchError("Redirect is missing a location")
                        current_url = urljoin(clean_url, location)
                        continue
                    body = await _read_bounded(response, max_bytes)
                    return FetchedPage(
                        url=clean_url,
                        status_code=response.status_code,
                        content_type=response.headers.get("content-type", ""),
                        body=body,
                    )
    except TimeoutError as exc:
        raise WebFetchError("Request timed out") from exc
    except httpx.HTTPError as exc:
        raise WebFetchError("Request failed") from exc
    raise WebFetchError("Too many redirects")
