import json

from app.services.kev_client import FetchResult, SourceError

SOURCES = [("cisa", "https://cisa.test/kev.json"), ("github", "https://github.test/kev.json")]


def record(number, **changes):
    return {
        "cveID": f"CVE-2026-{number:05d}", "vendorProject": "Test", "product": "Ürün",
        "vulnerabilityName": "Ad", "dateAdded": "2026-12-01", "shortDescription": "Açıklama",
        "requiredAction": "Yama", "dueDate": "2026-12-15",
        "knownRansomwareCampaignUse": "Unknown", "cwes": ["CWE-79"], **changes,
    }


def feed(records, released="2026-12-10T10:00:00.000Z", version="2026.12.10", **changes):
    return json.dumps({"catalogVersion": version, "dateReleased": released,
                       "count": len(records), "vulnerabilities": records, **changes}).encode()


class FakeSources:
    """Kaynak başına yanıt: bayt (200), '304' veya fırlatılacak istisna."""

    def __init__(self, cisa=None, github=None):
        self.responses = {SOURCES[0][1]: cisa, SOURCES[1][1]: github}
        self.calls = []

    def __call__(self, url, etag=None, last_modified=None):
        self.calls.append((url, etag))
        response = self.responses[url]
        if response is None:
            raise SourceError("erişilemiyor")
        if response == "304":
            return FetchResult(304, b"", etag, last_modified)
        return FetchResult(200, response, '"etag-1"', None)
