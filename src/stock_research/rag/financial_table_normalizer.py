
from pathlib import Path
from typing import Any

import pdfplumber


def normalize_financial_table(
    pdf_path: str | Path,
    target_page: int,
) -> list[dict[str, Any]]:
    """
    Extract and normalize financial rows from one PDF page.

    Each financial row contains its section, subsection,
    metric, original unit, and values by financial year.
    """

    file_path = Path(pdf_path)

    if not file_path.exists():
        raise FileNotFoundError(
            f"PDF file not found: {file_path}"
        )

    if target_page < 1:
        raise ValueError(
            "Target page must be a positive integer."
        )

    normalized_rows: list[dict[str, Any]] = []

    with pdfplumber.open(file_path) as pdf:

        if target_page > len(pdf.pages):
            raise ValueError(
                f"Page {target_page} does not exist. "
                f"PDF contains {len(pdf.pages)} pages."
            )

        # pdfplumber uses zero-based page indexing.
        page = pdf.pages[target_page - 1]

        tables = page.extract_tables()

        if not tables:
            raise ValueError(
                "No tables found on the selected page."
            )

        # This implementation currently processes the first table.
        table = tables[0]

        if not table or not table[0]:
            raise ValueError(
                "The extracted table is empty."
            )

        # The first row contains the financial year headers.
        header_row = table[0]

        if len(header_row) < 8:
            raise ValueError(
                "Unexpected table structure. "
                "Expected at least 8 columns."
            )

        # Preserve column positions, even if a header is empty.
        year_headers = [
            str(year).strip() if year else None
            for year in header_row[3:]
        ]

        if not year_headers:
            raise ValueError(
                "No financial year headers were found."
            )

        current_section = None
        current_subsection = None

        for row in table[1:]:

            if not row or len(row) < 8:
                continue

            first_column = (
                str(row[0]).strip()
                if row[0]
                else ""
            )

            metric_name = (
                str(row[1]).strip()
                if row[1]
                else ""
            )

            unit = (
                str(row[2]).strip()
                if row[2]
                else "Not specified"
            )

            # Identify the main financial sections.
            if first_column in ["XIII", "XIV", "XV"]:

                current_section = metric_name
                current_subsection = None

                continue

            raw_values = row[3:]

            # Identify whether this row contains any values.
            has_values = any(
                value and str(value).strip()
                for value in raw_values
            )

            # A row without values may be a subsection heading.
            if not has_values:

                if metric_name:
                    current_subsection = metric_name

                continue

            # Ignore rows without metric names.
            if not metric_name:
                continue

            if not current_section:
                continue

            # Preserve only non-empty year/value pairs.
            year_values = {}

            for year, value in zip(year_headers, raw_values):

                if not year:
                    continue

                if value is None or not str(value).strip():
                    continue

                year_values[year] = str(value).strip()

            if not year_values:
                continue

            normalized_row = {
                "section": current_section,
                "subsection": current_subsection,
                "metric": metric_name,
                "unit": unit,
                "values": year_values,
            }

            normalized_rows.append(normalized_row)

    return normalized_rows
