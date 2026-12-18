"""Inspect every CSV in data/raw and write a consolidated Markdown report."""

from __future__ import annotations

import csv
from pathlib import Path

import pandas as pd
from pandas.errors import EmptyDataError, ParserError


PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_INPUT_DIR = PROJECT_ROOT / "data" / "raw"
DEFAULT_REPORT_PATH = PROJECT_ROOT / "reports" / "csv_inspection.md"
ENCODINGS = ("utf-8-sig", "cp1252", "latin-1")


def read_csv_with_encoding(path: Path) -> tuple[pd.DataFrame, str]:
    """Read a CSV using common encodings, returning both data and encoding."""
    last_error: UnicodeDecodeError | None = None
    for encoding in ENCODINGS:
        try:
            return pd.read_csv(path, encoding=encoding), encoding
        except UnicodeDecodeError as error:
            last_error = error
    assert last_error is not None
    raise last_error


def inspect_raw_csv(path: Path, encoding: str) -> tuple[list[str], int]:
    """Return the original header and count fully blank data records."""
    with path.open("r", encoding=encoding, newline="") as file:
        reader = csv.reader(file)
        header = next(reader, [])
        blank_rows = sum(
            1
            for row in reader
            if not row or all(not value.strip() for value in row)
        )
    return header, blank_rows


def format_table(frame: pd.DataFrame) -> str:
    """Format a small dataframe without requiring an extra table dependency."""
    if frame.empty and len(frame.columns) == 0:
        return "(No columns or rows.)"
    return frame.to_string(index=False, max_cols=None, max_colwidth=100)


def inspect_file(path: Path) -> str:
    """Create one Markdown section containing a CSV's inspection results."""
    section = [f"## `{path.name}`", ""]

    try:
        frame, encoding = read_csv_with_encoding(path)
    except EmptyDataError:
        section.extend(
            ["**Could not inspect:** the file is empty or has no readable header.", ""]
        )
        return "\n".join(section)
    except (OSError, UnicodeDecodeError, ParserError, ValueError) as error:
        section.extend(
            [f"**Could not inspect:** `{type(error).__name__}: {error}`", ""]
        )
        return "\n".join(section)

    try:
        original_headers, blank_rows = inspect_raw_csv(path, encoding)
    except (OSError, UnicodeDecodeError, csv.Error) as error:
        original_headers, blank_rows = [], 0
        raw_read_problem = f"Raw CSV checks could not be completed: {type(error).__name__}: {error}"
    else:
        raw_read_problem = ""

    section.extend(
        [
            f"- **Shape:** `{frame.shape}` (rows, columns)",
            f"- **Encoding used:** `{encoding}`",
            "- **Data types (`.dtypes`):**",
            "",
            "```text",
            frame.dtypes.to_string() if len(frame.columns) else "(No columns)",
            "```",
            "- **First five rows (`.head()`):**",
            "",
            "```text",
            format_table(frame.head()),
            "```",
            "- **Anomaly checks:**",
        ]
    )

    anomalies: list[str] = []
    missing = frame.isna().sum()
    missing = missing[missing > 0]
    if not missing.empty:
        details = ", ".join(f"`{column}`: {int(count)}" for column, count in missing.items())
        anomalies.append(f"Missing values by column: {details}.")

    duplicate_rows = int(frame.duplicated().sum())
    if duplicate_rows:
        anomalies.append(f"Duplicate data rows: {duplicate_rows}.")

    empty_columns = [str(column) for column in frame.columns if frame[column].isna().all()]
    if empty_columns:
        anomalies.append("Completely empty columns: " + ", ".join(f"`{name}`" for name in empty_columns) + ".")

    blank_headers = [index + 1 for index, name in enumerate(original_headers) if not name.strip()]
    if blank_headers:
        anomalies.append("Blank column names at positions: " + ", ".join(map(str, blank_headers)) + ".")

    seen: set[str] = set()
    repeated_headers: list[str] = []
    for name in original_headers:
        if name in seen and name not in repeated_headers:
            repeated_headers.append(name)
        seen.add(name)
    if repeated_headers:
        anomalies.append("Duplicate column names in source header: " + ", ".join(f"`{name}`" for name in repeated_headers) + ".")

    if blank_rows:
        anomalies.append(f"Completely blank data records in the source file: {blank_rows}.")

    if raw_read_problem:
        anomalies.append(raw_read_problem)

    if anomalies:
        section.extend(f"  - {item}" for item in anomalies)
    else:
        section.append("  - No issues found by the general checks in this script.")

    section.append("")
    return "\n".join(section)


def build_report(input_dir: Path, report_path: Path) -> None:
    """Inspect all CSV files in ``input_dir`` and write one combined report."""
    csv_files = sorted(input_dir.glob("*.csv"), key=lambda path: path.name.casefold())
    report = [
        "# CSV Inspection Report",
        "",
        f"Input directory: `{input_dir}`",
        f"CSV files discovered: **{len(csv_files)}**",
        "",
        "Checks are schema-independent. They report observable issues but do not infer which columns a dataset is expected to contain.",
        "",
    ]

    if not csv_files:
        report.append("No CSV files were found in the input directory.")
    else:
        report.extend(inspect_file(path) for path in csv_files)

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(report).rstrip() + "\n", encoding="utf-8")


def main() -> None:
    build_report(DEFAULT_INPUT_DIR, DEFAULT_REPORT_PATH)


if __name__ == "__main__":
    main()
