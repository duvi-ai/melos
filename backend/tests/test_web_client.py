import socket
from collections.abc import AsyncIterator
from typing import Any

import httpx
import pytest

from app.clients import web


def _addrinfo(ip: str) -> list[tuple[Any, ...]]:
    family = socket.AF_INET6 if ":" in ip else socket.AF_INET
    return [(family, socket.SOCK_STREAM, 6, "", (ip, 443))]


@pytest.mark.parametrize(
    "url",
    [
        "http://example.com/client.json",
        "https://user:pass@example.com/client.json",
        "https://example.com:8443/client.json",
        "https://127.0.0.1/client.json",
        "https://169.254.169.254/latest/meta-data/",
        "https://10.0.0.1/client.json",
        "https://172.16.0.1/client.json",
        "https://192.168.1.1/client.json",
        "https://[::1]/client.json",
        "https://[::ffff:127.0.0.1]/client.json",
    ],
)
async def test_refuses_unsafe_urls_and_private_ips(url: str) -> None:
    with pytest.raises(web.WebFetchError):
        await web.fetch_https(url)


async def test_refuses_hostname_resolving_to_private_address(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(socket, "getaddrinfo", lambda *_a, **_kw: _addrinfo("127.0.0.1"))
    with pytest.raises(web.WebFetchError, match="non-public"):
        await web.fetch_https("https://public-looking.example.com/client.json")

    def mixed_ips(*_a: object, **_kw: object) -> list[tuple[Any, ...]]:
        return _addrinfo("93.184.216.34") + _addrinfo("10.0.0.1")

    monkeypatch.setattr(socket, "getaddrinfo", mixed_ips)
    with pytest.raises(web.WebFetchError, match="non-public"):
        await web.fetch_https("https://mixed.example.com/client.json")


async def test_refuses_redirect_to_private_address_and_pins_ip_with_sni(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[tuple[str, str | None, str | None]] = []

    def fake_resolve(host: str, *_a: object, **_kw: object) -> list[tuple[Any, ...]]:
        if host == "agent.example.com":
            return _addrinfo("93.184.216.34")
        if host == "internal.example.com":
            return _addrinfo("169.254.169.254")
        raise AssertionError(f"unexpected host {host}")

    class FakeClient:
        def __init__(self, **_kwargs: object) -> None:
            pass

        async def __aenter__(self) -> "FakeClient":
            return self

        async def __aexit__(self, *_args: object) -> None:
            return None

        def stream(
            self,
            _method: str,
            url: str,
            *,
            headers: dict[str, str],
            extensions: dict[str, object],
        ) -> "FakeResponse":
            seen.append((url, headers.get("Host"), str(extensions.get("sni_hostname"))))
            return FakeResponse(
                302,
                {"location": "https://internal.example.com/secret"},
                b"",
            )

    class FakeResponse:
        def __init__(self, status_code: int, headers: dict[str, str], body: bytes) -> None:
            self.status_code = status_code
            self.headers = httpx.Headers(headers)
            self._body = body

        async def __aenter__(self) -> "FakeResponse":
            return self

        async def __aexit__(self, *_args: object) -> None:
            return None

        async def aiter_bytes(self) -> AsyncIterator[bytes]:
            yield self._body

    monkeypatch.setattr(socket, "getaddrinfo", fake_resolve)
    monkeypatch.setattr(httpx, "AsyncClient", FakeClient)

    with pytest.raises(web.WebFetchError, match="non-public"):
        await web.fetch_https("https://agent.example.com/client.json")

    assert seen == [
        ("https://93.184.216.34:443/client.json", "agent.example.com", "agent.example.com")
    ]


async def test_refuses_too_many_redirects_and_oversized_body(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(socket, "getaddrinfo", lambda *_a, **_kw: _addrinfo("93.184.216.34"))

    class FakeResponse:
        def __init__(self, status_code: int, headers: dict[str, str], body: bytes) -> None:
            self.status_code = status_code
            self.headers = httpx.Headers(headers)
            self._body = body

        async def __aenter__(self) -> "FakeResponse":
            return self

        async def __aexit__(self, *_args: object) -> None:
            return None

        async def aiter_bytes(self) -> AsyncIterator[bytes]:
            yield self._body

    def make_client(status_code: int, headers: dict[str, str], body: bytes) -> type[object]:
        class FakeClient:
            def __init__(self, **_kwargs: object) -> None:
                pass

            async def __aenter__(self) -> "FakeClient":
                return self

            async def __aexit__(self, *_args: object) -> None:
                return None

            def stream(self, *_args: object, **_kwargs: object) -> FakeResponse:
                return FakeResponse(status_code, headers, body)

        return FakeClient

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        make_client(302, {"location": "https://agent.example.com/loop"}, b""),
    )
    with pytest.raises(web.WebFetchError, match="redirects"):
        await web.fetch_https("https://agent.example.com/start")

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        make_client(200, {"content-type": "application/json"}, b"a" * (web.MAX_BYTES + 1)),
    )
    with pytest.raises(web.WebFetchError, match="maximum size"):
        await web.fetch_https("https://agent.example.com/huge")
