"""Service tests: a real count, a real zero, and the difference between them."""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import federal_register  # noqa: E402
from src.service import FilingsService  # noqa: E402

TODAY = date(2026, 12, 1)
PAYLOAD = {
    "count": 14,
    "results": [
        {"title": "Self-Regulatory Organizations; MEMX LLC", "publication_date": "2026-11-20",
         "html_url": "https://www.federalregister.gov/d/2026-1", "type": "Notice"},
        {"title": "Airworthiness Directives; Airbus SAS", "publication_date": "2026-11-18",
         "html_url": "https://www.federalregister.gov/d/2026-2", "type": "Rule"},
    ],
}


def fetcher(payload):
    def _fetch(url: str, timeout: float = 20.0):
        if isinstance(payload, Exception):
            raise payload
        return payload
    return _fetch


def service(tmp_path, payload) -> FilingsService:
    return FilingsService(tmp_path, fetch=fetcher(payload), today=TODAY)


def test_counts_the_whole_result_set_not_just_the_page(tmp_path):
    answer = service(tmp_path, PAYLOAD).answer("Apple Inc.", "last 12 months")
    assert answer.status == "ok"
    assert answer.filing_count == 14
    assert len(answer.urls) == 2
    assert answer.source == "federal-register"


def test_the_window_reaches_the_query(tmp_path):
    seen = {}

    def _fetch(url, timeout=20.0):
        seen["url"] = url
        return PAYLOAD

    svc = FilingsService(tmp_path, fetch=_fetch, today=TODAY)
    svc.answer("Tesla", "2025")
    assert "2025-01-01" in seen["url"] and "2025-12-31" in seen["url"]
    assert "Tesla" in seen["url"]


def test_a_real_zero_stays_ok(tmp_path):
    # The API omits "results" entirely when nothing matches; that is a zero, not an error.
    answer = service(tmp_path, {"description": "no documents", "count": 0}).answer("Nobody Ltd", "last 12 months")
    assert answer.status == "ok"
    assert answer.filing_count == 0


def test_upstream_failure_is_unresolved_not_zero(tmp_path):
    answer = service(tmp_path, federal_register.UpstreamError("HTTP 503 from federalregister.gov")).answer(
        "Apple Inc.", "last 12 months")
    assert answer.status == "unresolved"
    assert "503" in answer.note


def test_unparseable_period_asks_nothing(tmp_path):
    answer = service(tmp_path, PAYLOAD).answer("Apple Inc.", "recently")
    assert answer.status == "unresolved"
    assert answer.filing_count == 0


def test_body_carries_only_the_declared_fields(tmp_path):
    body = service(tmp_path, PAYLOAD).answer("Apple Inc.", "last 12 months").body()
    assert set(body) == {"entity", "filing_count", "filings", "urls"}
    assert isinstance(body["filing_count"], int)
    assert body["filings"][0].startswith("Notice")
