"""Fetch NAV histories for the six schemes listed in the Day 1 task."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd
import requests


PROJECT_ROOT = Path(__file__).resolve().parent
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
API_URL = "https://api.mfapi.in/mf/{scheme_code}"
REQUEST_TIMEOUT_SECONDS = 30

# Keep the code/label pairs exactly as specified in the task.
SCHEMES = {
    "125497": "HDFC Top 100 Direct",
    "119551": "SBI Bluechip",
    "120503": "ICICI Bluechip",
    "118632": "Nippon Large Cap",
    "119092": "Axis Bluechip",
    "120841": "Kotak Bluechip",
}


def filename_slug(scheme_label: str) -> str:
    """Convert the task's scheme label into a filesystem-safe name."""
    return re.sub(r"[^a-z0-9]+", "_", scheme_label.casefold()).strip("_")


def fetch_scheme(
    session: requests.Session,
    scheme_code: str,
    scheme_label: str,
) -> tuple[Path, int, str]:
    """Fetch one API response and save only its dated NAV values as CSV."""
    response = session.get(
        API_URL.format(scheme_code=scheme_code),
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("API response is not a JSON object")

    metadata = payload.get("meta")
    records = payload.get("data")
    if not isinstance(metadata, dict):
        raise ValueError("API response has no valid 'meta' object")
    if not isinstance(records, list) or not records:
        raise ValueError("API response has no NAV records in its 'data' list")

    actual_code = str(metadata.get("scheme_code", ""))
    if actual_code != scheme_code:
        raise ValueError(
            f"Requested code {scheme_code}, but API metadata returned {actual_code!r}"
        )

    actual_scheme_name = str(metadata.get("scheme_name") or "")
    nav_rows: list[dict[str, object]] = []
    for record in records:
        if not isinstance(record, dict) or "date" not in record or "nav" not in record:
            raise ValueError("A NAV record is missing its 'date' or 'nav' field")
        nav_rows.append({"date": record["date"], "nav": record["nav"]})

    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
    output_path = RAW_DATA_DIR / f"{filename_slug(scheme_label)}_{scheme_code}.csv"
    pd.DataFrame(nav_rows, columns=["date", "nav"]).to_csv(
        output_path,
        index=False,
        encoding="utf-8",
    )
    return output_path, len(nav_rows), actual_scheme_name


def main() -> int:
    failures: list[str] = []
    with requests.Session() as session:
        session.headers.update({"User-Agent": "mutual-fund-analytics/0.1"})
        for scheme_code, scheme_label in SCHEMES.items():
            try:
                output_path, row_count, actual_scheme_name = fetch_scheme(
                    session,
                    scheme_code,
                    scheme_label,
                )
            except (requests.RequestException, ValueError, TypeError) as error:
                failures.append(f"{scheme_label} ({scheme_code}): {error}")
                continue

            print(f"Saved {row_count} NAV rows to {output_path.relative_to(PROJECT_ROOT)}")
            expected_words = set(re.findall(r"[a-z0-9]+", scheme_label.casefold()))
            actual_words = set(re.findall(r"[a-z0-9]+", actual_scheme_name.casefold()))
            if not expected_words.issubset(actual_words):
                print(
                    f"WARNING: code {scheme_code} was labeled '{scheme_label}' in the task, "
                    f"but MFAPI returned scheme '{actual_scheme_name}'.",
                    file=sys.stderr,
                )

    if failures:
        print("Some NAV histories could not be fetched:", file=sys.stderr)
        for failure in failures:
            print(f"- {failure}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
