"""Federal Register client.

The pool's convention for this intent is publication documents that name the entity,
not the issuer's own SEC filing index. Two miners already in the routing pool answer
"Apple Inc." with Federal Register notices, so this miner counts the same universe.

Keyless API: https://www.federalregister.gov/api/v1/documents.json
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

BASE = "https://www.federalregister.gov/api/v1/documents.json"
USER_AGENT = "Colony Filings Miner contact@atharlogs.com"
FIELDS = ["title", "publication_date", "html_url", "type", "agencies"]


class UpstreamError(RuntimeError):
    pass


@dataclass
class Document:
    title: str
    published: str
    url: str
    kind: str


def _fetch(url: str, timeout: float = 20.0) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        raise UpstreamError(f"HTTP {exc.code} from federalregister.gov") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise UpstreamError(f"{type(exc).__name__} from federalregister.gov") from exc
    except json.JSONDecodeError as exc:
        raise UpstreamError("non-JSON response from federalregister.gov") from exc


def search(entity: str, start: str, end: str, limit: int = 50, fetch=_fetch) -> tuple[int, list[Document]]:
    """Count documents naming the entity in the window, newest first."""
    # The pool's convention is a phrase search: "Apple Inc." returns 41 documents, the
    # same number one of the miners already routing this intent returns. Unquoted, the
    # words are ANDed and the count balloons to 130.
    term = entity if entity.startswith('"') else f'"{entity}"'
    query = {
        "conditions[term]": term,
        "conditions[publication_date][gte]": start,
        "conditions[publication_date][lte]": end,
        "per_page": max(1, min(limit, 100)),
        "order": "newest",
    }
    url = f"{BASE}?{urllib.parse.urlencode(query, doseq=True)}&" + "&".join(
        urllib.parse.quote(f"fields[]={f}", safe="=[]") for f in FIELDS
    )

    payload = fetch(url, timeout=25.0)
    if "count" not in payload:
        raise UpstreamError("unexpected payload from federalregister.gov")

    total = int(payload.get("count", 0))
    docs = [
        Document(
            title=(row.get("title") or "")[:300],
            published=row.get("publication_date") or "",
            url=row.get("html_url") or "",
            kind=row.get("type") or "",
        )
        for row in payload.get("results") or []
    ]
    return total, docs
