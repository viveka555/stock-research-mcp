
from typing import Any

from stock_research.rag.financial_schema import (
    create_financial_record,
)


# ---------------------------------------------------------
# 1. MAP EXTRACTED UNITS TO CONTROLLED UNITS
# ---------------------------------------------------------

def normalize_financial_unit(unit_raw: str) -> str:

    unit = unit_raw.strip().lower()

    if unit == "%":
        return "PERCENTAGE"

    elif unit == "ratio":
        return "RATIO"

    elif unit == "days":
        return "DAYS"

    elif unit == "times":
        return "TIMES"

    # Currency symbols have not yet been visually verified.
    # Preserve the raw unit without guessing its meaning.
    else:
        return "NOT_SPECIFIED"


# ---------------------------------------------------------
# 2. DETERMINE FINANCIAL RECORD TYPE
# ---------------------------------------------------------

def determine_record_type(section: str) -> str:

    section_lower = section.lower()

    if "segment revenue" in section_lower:
        return "segment_table"

    elif "ratio" in section_lower:
        return "financial_ratio"

    else:
        return "financial_table"


# ---------------------------------------------------------
# 3. CONVERT NORMALIZED ROWS INTO VALIDATED RECORDS
# ---------------------------------------------------------

def build_financial_records(
    normalized_rows: list[dict[str, Any]],
    company: str,
    fiscal_year: str,
    source: str,
    page: int,
    table_id: str,
) -> list[dict[str, Any]]:

    validated_records = []

    for row in normalized_rows:

        # Preserve the unit exactly as extracted.
        unit_raw = row["unit"]

        # Convert only units we can identify confidently.
        unit_normalized = normalize_financial_unit(unit_raw)

        # Identify the type of financial record.
        record_type = determine_record_type(row["section"])

        # Scope is not explicitly identified on page 333.
        reporting_scope = "not_identified"

        # Only segment revenue has matching CFS figures
        # on page 326 that support a probable inference.
        if "segment revenue" in row["section"].lower():

            scope_inference = "probable_consolidated"

            scope_evidence = (
                "Page 333 segment revenue figures match "
                "the consolidated operating segment figures "
                "on page 326 after rounding."
            )

        else:

            scope_inference = "unknown"
            scope_evidence = None

        # Create a validated financial record.
        record = create_financial_record(
            company=company,
            document_type="annual_report",

            section=row["section"],
            subsection=row.get("subsection"),
            metric=row["metric"],

            unit_raw=unit_raw,
            unit_normalized=unit_normalized,

            values=row["values"],

            reporting_scope=reporting_scope,
            scope_evidence=scope_evidence,
            scope_inference=scope_inference,

            fiscal_year=fiscal_year,

            source=source,
            page=page,
            table_id=table_id,

            record_type=record_type,
            extraction_method="pdfplumber",
        )

        validated_records.append(record)

    return validated_records
