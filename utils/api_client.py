"""
HTTP client for the USPTO Open Data Portal (ODP) API.

Base URL : https://api.uspto.gov
Docs     : https://data.uspto.gov/apis/getting-started

Handles authentication (X-API-KEY header), rate-limiting, and retries.
"""

import sys
import time

import requests
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

# ──────────────────────────────────────────────
# USPTO Open Data Portal  (ODP)
# ──────────────────────────────────────────────
ODP_BASE_URL = "https://api.uspto.gov/api/v1"
SEARCH_BATCH_SIZE = 25  # patent numbers per POST request


class RateLimitError(Exception):
    """Raised when the API returns HTTP 429."""


class USPTOClient:
    """Thin wrapper around the USPTO ODP Patent Search API."""

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = ODP_BASE_URL
        self.session = requests.Session()
        self.session.headers.update(
            {
                "X-API-KEY": api_key,
                "Accept": "application/json",
                "Content-Type": "application/json",
            }
        )
        self._last_request_time: float = 0
        # ODP allows burst of ~4-15 req/s but only 1 concurrent request
        self._min_interval = 0.25  # 4 req/s to stay safe

    # ── internal helpers ────────────────────────

    def _rate_limit_wait(self):
        elapsed = time.time() - self._last_request_time
        if elapsed < self._min_interval:
            time.sleep(self._min_interval - elapsed)
        self._last_request_time = time.time()

    @retry(
        stop=stop_after_attempt(5),
        wait=wait_exponential(multiplier=1, min=1, max=30),
        retry=retry_if_exception_type(
            (requests.exceptions.Timeout, requests.exceptions.ConnectionError, RateLimitError)
        ),
    )
    def _post(self, endpoint: str, payload: dict) -> dict:
        self._rate_limit_wait()
        resp = self.session.post(
            f"{self.base_url}{endpoint}",
            json=payload,
            timeout=60,
        )
        if resp.status_code == 429:
            wait_secs = float(resp.headers.get("Retry-After", 1))
            print(f"  ⏳ Rate-limited — waiting {wait_secs}s …", file=sys.stderr)
            time.sleep(wait_secs)
            raise RateLimitError("429 Too Many Requests")
        resp.raise_for_status()
        return resp.json()

    # ── public API ──────────────────────────────

    def get_inventors_for_patents(self, patent_numbers: list[str]) -> dict:
        """
        Look up inventor information for every patent number in the list.

        Returns
        -------
        dict   patent_number → patent record (dict) from the ODP response
               Each record contains at minimum ``applicationMetaData`` with
               ``inventorBag``, ``inventionTitle``, and ``patentNumber``.
        """
        all_results: dict = {}
        found_numbers: set[str] = set()

        for i in range(0, len(patent_numbers), SEARCH_BATCH_SIZE):
            batch = patent_numbers[i : i + SEARCH_BATCH_SIZE]
            query_str = self._build_query(batch)
            payload = {
                "q": query_str,
                "fields": [
                    "applicationNumberText",
                    "applicationMetaData",
                ],
                "pagination": {
                    "offset": 0,
                    "limit": len(batch),
                },
            }
            try:
                data = self._post("/patent/applications/search", payload)
                for record in data.get("patentFileWrapperDataBag", []):
                    meta = record.get("applicationMetaData", {})
                    pnum = meta.get("patentNumber", "")
                    if pnum:
                        all_results[pnum] = record
                        found_numbers.add(pnum)
            except requests.exceptions.HTTPError as exc:
                print(
                    f"  ✗ API error for batch {batch[0]}–{batch[-1]}: {exc}",
                    file=sys.stderr,
                )
            except Exception as exc:
                print(f"  ✗ Unexpected error: {exc}", file=sys.stderr)

        # Warn about any patents that came back empty
        missed = [p for p in patent_numbers if p not in found_numbers]
        if missed:
            print(
                f"  ⚠ No results for {len(missed)} patent(s): {', '.join(missed)}",
                file=sys.stderr,
            )

        return all_results

    # ── query construction ──────────────────────

    @staticmethod
    def _build_query(patent_numbers: list[str]) -> str:
        """
        Build an ODP simplified-query string to match one or more patent
        numbers.

        Single:   applicationMetaData.patentNumber:12000000
        Multiple: applicationMetaData.patentNumber:12000000 OR applicationMetaData.patentNumber:11466319
        """
        clauses = [
            f"applicationMetaData.patentNumber:{n}" for n in patent_numbers
        ]
        return " OR ".join(clauses)
