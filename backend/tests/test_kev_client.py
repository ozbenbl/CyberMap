import httpx
import pytest
import respx

from app.services.kev_client import SourceError, fetch

URL = "https://example.test/kev.json"


@respx.mock
def test_conditional_headers_and_304():
    route = respx.get(URL).respond(304)
    result = fetch(URL, etag='"abc"', last_modified="Mon, 14 Dec 2026 00:00:00 GMT")
    assert result.status == 304
    sent = route.calls.last.request.headers
    assert sent["if-none-match"] == '"abc"' and "if-modified-since" in sent


@respx.mock
def test_200_returns_validators():
    respx.get(URL).respond(200, content=b"{}", headers={"ETag": '"e"'})
    result = fetch(URL)
    assert (result.body, result.etag) == (b"{}", '"e"')


@respx.mock
@pytest.mark.parametrize("status", [304, 403, 500])
def test_unusable_status(status):
    respx.get(URL).respond(status)
    with pytest.raises(SourceError):
        fetch(URL)


@respx.mock
def test_timeout():
    respx.get(URL).mock(side_effect=httpx.ConnectTimeout("zaman aşımı"))
    with pytest.raises(SourceError):
        fetch(URL)
