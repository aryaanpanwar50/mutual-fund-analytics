"""Summarize fund-master values and compare its AMFI codes with NAV history."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
from pandas.errors import EmptyDataError, ParserError


PROJECT_ROOT = Path(__file__).resolve().parent
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
REPORT_PATH = PROJECT_ROOT / "reports" / "fund_master_quality.md"

FUND_MASTER_SIGNATURE = {
    "amfi_code",
    "fund_house",
    "category",
    "sub_category",
}
NAV_HISTORY_SIGNATURE = {"amfi_code", "date", "nav"}
SEBI_SCHEME_CODE_REFERENCE = (
    "https://www.sebi.gov.in/sebi_data/commondocs/may-2023/"
    "Formats%20for%20Master%20Circular%20for%20Mutual%20Funds%20as%20on%20"
    "March%2031%2C%202023_p.pdf#page=220"
)


def column_name(value: object) -> str:
    """Normalize a column label for schema matching."""
    return str(value).strip().casefold()


def normalize_code(value: object) -> str | None:
    """Normalize an AMFI code as an identifier string, not a number."""
    if pd.isna(value):
        return None
    code = str(value).strip()
    if not code or code.casefold() in {"nan", "none", "<na>"}:
        return None
    if re.fullmatch(r"\d+\.0", code):
        code = code[:-2]
    return code


def read_csv_header(path: Path) -> set[str]:
    """Read just a CSV's header for automatic source-file discovery."""
    frame = pd.read_csv(path, nrows=0, encoding="utf-8-sig")
    return {column_name(column) for column in frame.columns}


def find_source_csv(required_columns: set[str], description: str) -> Path:
    """Find exactly one CSV whose columns match the requested signature."""
    matches: list[Path] = []
    for path in sorted(RAW_DATA_DIR.glob("*.csv"), key=lambda item: item.name.casefold()):
        try:
            columns = read_csv_header(path)
        except (OSError, UnicodeError, EmptyDataError, ParserError, ValueError):
            continue
        if required_columns.issubset(columns):
            matches.append(path)

    if len(matches) != 1:
        found = ", ".join(path.name for path in matches) or "none"
        raise RuntimeError(
            f"Expected exactly one {description} CSV with columns "
            f"{sorted(required_columns)}, found {len(matches)}: {found}"
        )
    return matches[0]


def load_source(path: Path, code_column: str) -> pd.DataFrame:
    """Load a source CSV while preserving its code column as text."""
    frame = pd.read_csv(path, dtype={code_column: "string"}, encoding="utf-8-sig")
    frame.columns = [column_name(column) for column in frame.columns]
    return frame


def format_value_counts(frame: pd.DataFrame, column: str) -> list[str]:
    """Render distinct values and row counts for a classification column."""
    counts = frame[column].fillna("(missing)").astype(str).value_counts(dropna=False)
    if counts.empty:
        return ["- No values found."]
    return [f"- `{value}` — `{int(count)}` row(s)" for value, count in counts.sort_index(key=lambda index: index.str.casefold()).items()]


def code_length_summary(codes: set[str]) -> list[str]:
    """Summarize observed code lengths without interpreting their digits."""
    if not codes:
        return ["No non-missing codes were found."]
    lengths = pd.Series([len(code) for code in codes]).value_counts().sort_index()
    return [f"- {int(length)} character(s): {int(count)} distinct code(s)" for length, count in lengths.items()]


def markdown_code_list(codes: set[str]) -> str:
    return ", ".join(f"`{code}`" for code in sorted(codes)) if codes else "None"


def build_report() -> None:
    """Create the fund-master summary and AMFI-code quality report."""
    fund_path = find_source_csv(FUND_MASTER_SIGNATURE, "fund master")
    nav_path = find_source_csv(NAV_HISTORY_SIGNATURE, "NAV history")
    fund_master = load_source(fund_path, "amfi_code")
    nav_history = load_source(nav_path, "amfi_code")

    report = [
        "# Fund Master and NAV History Quality Summary",
        "",
        f"Fund master source: `{fund_path.name}`",
        f"NAV history source: `{nav_path.name}`",
        f"Fund master shape: `{fund_master.shape}` (rows, columns)",
        f"NAV history shape: `{nav_history.shape}` (rows, columns)",
        "",
        "## Fund master values",
        "",
    ]

    for title, column in [
        ("Fund houses", "fund_house"),
        ("Categories", "category"),
        ("Sub-categories", "sub_category"),
    ]:
        report.extend([f"### {title}", "", *format_value_counts(fund_master, column), ""])

    risk_column = next(
        (name for name in ("risk_grade", "risk_category") if name in fund_master.columns),
        None,
    )
    report.extend(["### Risk values", ""])
    if risk_column is None:
        report.extend(
            [
                "The fund master has neither a `risk_grade` nor a `risk_category` column, so risk values cannot be summarized from this file.",
                "",
            ]
        )
    else:
        label = "risk grades" if risk_column == "risk_grade" else "risk classifications"
        report.extend(
            [
                f"The source column is `{risk_column}`; the values below are its distinct {label}.",
                "",
                *format_value_counts(fund_master, risk_column),
                "",
            ]
        )

    master_codes = {
        code
        for code in (normalize_code(value) for value in fund_master["amfi_code"])
        if code is not None
    }
    nav_codes = {
        code
        for code in (normalize_code(value) for value in nav_history["amfi_code"])
        if code is not None
    }
    missing_nav_codes = master_codes - nav_codes
    extra_nav_codes = nav_codes - master_codes
    missing_master_codes = int(fund_master["amfi_code"].isna().sum())
    missing_nav_code_rows = int(nav_history["amfi_code"].isna().sum())
    normalized_master_codes = fund_master["amfi_code"].map(normalize_code)
    duplicate_master_rows = int(
        normalized_master_codes[normalized_master_codes.notna()].duplicated(keep="first").sum()
    )
    nav_code_date = pd.DataFrame(
        {
            "amfi_code": nav_history["amfi_code"].map(normalize_code),
            "date": nav_history["date"],
        }
    )
    valid_nav_code_date = nav_code_date[nav_code_date["amfi_code"].notna()]
    duplicate_nav_date_rows = int(
        valid_nav_code_date.duplicated(subset=["amfi_code", "date"]).sum()
    )

    report.extend(
        [
            "## AMFI scheme-code comparison",
            "",
            f"- Distinct non-missing codes in fund master: **{len(master_codes)}**",
            f"- Distinct non-missing codes in NAV history: **{len(nav_codes)}**",
            f"- Fund-master codes with at least one NAV-history row: **{len(master_codes & nav_codes)} / {len(master_codes)}**",
            f"- Missing code values in fund master rows: **{missing_master_codes}**",
            f"- Missing code values in NAV history rows: **{missing_nav_code_rows}**",
            f"- Repeated AMFI codes in fund master rows: **{duplicate_master_rows}**",
            f"- Repeated `(amfi_code, date)` rows in NAV history: **{duplicate_nav_date_rows}**",
            "",
            "### Fund-master codes absent from NAV history",
            "",
            markdown_code_list(missing_nav_codes),
            "",
            "### NAV-history codes absent from fund master",
            "",
            markdown_code_list(extra_nav_codes),
            "",
            "## AMFI scheme-code structure",
            "",
            "The code is used as a scheme identifier. The comparison treats it as text and matches the complete code; it does not interpret digit groups as a fund house, category, or risk grade. The dataset’s observed code lengths are:",
            "",
            *code_length_summary(master_codes),
            "",
            f"SEBI's mutual-fund data format describes a scheme code as unique for a scheme; see the [SEBI format reference]({SEBI_SCHEME_CODE_REFERENCE}).",
            "",
            "## Data quality summary",
            "",
        ]
    )

    if missing_nav_codes:
        report.append(
            f"Not all fund-master codes have NAV history: **{len(missing_nav_codes)}** distinct code(s) are missing. See the list above."
        )
    else:
        report.append("Every non-missing fund-master code appears at least once in NAV history.")
    if extra_nav_codes:
        report.append(
            f"NAV history also contains **{len(extra_nav_codes)}** code(s) absent from the fund master; these are listed above for review."
        )
    if missing_master_codes or missing_nav_code_rows:
        report.append("One or both source files contain rows without an AMFI code.")
    if duplicate_master_rows or duplicate_nav_date_rows:
        report.append("Repeated code records were found; review the duplicate counts above. Repeated codes across different NAV dates are expected, while repeated code/date pairs may indicate duplicate NAV rows.")
    if not any((missing_nav_codes, extra_nav_codes, missing_master_codes, missing_nav_code_rows, duplicate_master_rows, duplicate_nav_date_rows)):
        report.append("No missing codes, unmatched codes, or repeated code records were found by these checks.")

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text("\n".join(report).rstrip() + "\n", encoding="utf-8")


if __name__ == "__main__":
    build_report()
