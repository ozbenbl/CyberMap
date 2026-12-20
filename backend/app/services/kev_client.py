"""KEV kaynaklarına koşullu HTTP isteği. TLS doğrulaması her zaman açıktır."""
from dataclasses import dataclass

import httpx

MAX_BYTES = 30 * 1024 * 1024
TIMEOUT = httpx.Timeout(60.0, connect=15.0)


class SourceError(Exception):
    """Kaynaktan kullanılabilir yanıt alınamadı."""


@dataclass(frozen=True)
class FetchResult:
    status: int  # 200 veya 304
    body: bytes
    etag: str | None
    last_modified: str | None


def fetch(url: str, etag: str | None = None, last_modified: str | None = None) -> FetchResult:
    headers = {"User-Agent": "cybermap-tr-sync"}
    if etag:
        headers["If-None-Match"] = etag
    if last_modified:
        headers["If-Modified-Since"] = last_modified
    try:
        with httpx.Client(timeout=TIMEOUT, follow_redirects=True) as client:
            with client.stream("GET", url, headers=headers) as response:
                status = response.status_code
                if status == 304:
                    if not (etag or last_modified):
                        raise SourceError("koşulsuz isteğe 304 döndü")
                    return FetchResult(304, b"", etag, last_modified)
                if status != 200:
                    raise SourceError(f"HTTP {status}")
                body = bytearray()
                for chunk in response.iter_bytes():
                    body.extend(chunk)
                    if len(body) > MAX_BYTES:
                        raise SourceError("yanıt beklenenden çok büyük")
                return FetchResult(200, bytes(body), response.headers.get("etag"),
                                   response.headers.get("last-modified"))
    except httpx.HTTPError as error:
        raise SourceError(f"{type(error).__name__}: {error}") from error
