import asyncio
import logging
import socket
from ipaddress import ip_address

import httpx

SECONDS = 10
MOST_BYTES = 2 * 1024 * 1024
MOST_REDIRECTS = 3

logger = logging.getLogger(__name__)


class WebError(Exception):
    pass


def _parse(url: str) -> httpx.URL:
    address = httpx.URL(url)
    if address.scheme != "https" or address.port is not None or not address.host:
        raise WebError("only https on port 443 is allowed")
    if address.userinfo:
        raise WebError("a name or password in an address isn't allowed")
    return address


async def _find_public_ip(host: str) -> str:
    found = await asyncio.get_running_loop().getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    addresses = [ip_address(str(entry[4][0]).partition("%")[0]) for entry in found]
    if not all(address.is_global and not address.is_multicast for address in addresses):
        raise WebError("the address isn't public")
    return str(addresses[0])


async def _read_body(response: httpx.Response) -> bytes:
    body = bytearray()
    async for chunk in response.aiter_bytes():
        body += chunk
        if len(body) > MOST_BYTES:
            raise WebError("the answer is too large")
    return bytes(body)


async def _follow(client: httpx.AsyncClient, url: str) -> bytes:
    address = _parse(url)
    for _ in range(MOST_REDIRECTS + 1):
        host = address.raw_host.decode()
        async with client.stream(
            "GET",
            address.copy_with(host=await _find_public_ip(host)),
            headers={"Host": host},
            extensions={"sni_hostname": host},
        ) as response:
            if response.has_redirect_location:
                address = _parse(str(address.join(response.headers["location"])))
                continue
            if response.status_code != 200:
                raise WebError(f"it answered {response.status_code}")
            return await _read_body(response)
    raise WebError("too many redirects")


async def read(url: str) -> bytes:
    client = httpx.AsyncClient(
        timeout=SECONDS,
        trust_env=False,
        limits=httpx.Limits(max_keepalive_connections=0),
    )
    try:
        async with asyncio.timeout(SECONDS), client:
            return await _follow(client, url)
    except (WebError, httpx.HTTPError, httpx.InvalidURL, OSError, UnicodeError) as error:
        logger.warning("unable to read url=%s error=%r", url, error)
        raise WebError("Unable to read this address") from error
