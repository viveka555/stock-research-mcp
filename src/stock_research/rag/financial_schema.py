
from typing import Any


# ---------------------------------------------------------
# 1. CONTROLLED VALUES
# ---------------------------------------------------------

VALID_REPORTING_SCOPES = [
    "consolidated",
    "standalone",
    "not_identified",
]

VALID_SCOPE_INFERENCES = [
    "probable_consolidated",
    "probable_standalone",
    "unknown",
]

VALID_UNITS = [
    "INR",
    "INR_THOUSAND",
    "INR_LAKH",
    "INR_CRORE",
    "INR_MILLION",
    "INR_BILLION",
    "PERCENTAGE",
    "RATIO",
    "DAYS",
    "TIMES",
    "PER_SHARE",
    "NOT_SPECIFIED",
]

VALID_RECORD_TYPES = [
    "financial_table",
    "segment_table",
    "financial_ratio",
    "financial_statement",
    "narrative",
]


# ---------------------------------------------------------
# 2. CREATE A VALIDATED FINANCIAL RECORD
# ---------------------------------------------------------

def create_financial_record(
    company: str,
    document_type: str,
    section: str,
    metric: str,
    unit_raw: str,
    unit_normalized: str,
    values: dict[str, str],
    reporting_scope: str,
    scope_evidence: str | None,
    scope_inference: str,
    fiscal_year: str,
    source: str,
    page: int,
    table_id: str,
    record_type: str,
    extraction_method: str,
    subsection: str | None = None,
) -> dict[str, Any]:

    """
    Create and validate one financial table record.

    The function preserves the original extracted values
    and validates important financial metadata.
    """

    # -----------------------------------------------------
    # 3. VALIDATE REQUIRED TEXT FIELDS
    # -----------------------------------------------------

    required_fields = {
        "company": company,
        "document_type": document_type,
        "section": section,
        "metric": metric,
        "fiscal_year": fiscal_year,
        "source": source,
        "table_id": table_id,
        "extraction_method": extraction_method,
    }

    for field_name, field_value in required_fields.items():

        if not isinstance(field_value, str) or not field_value.strip():
            raise ValueError(
                f"{field_name} cannot be empty."
            )

    # -----------------------------------------------------
    # 4. VALIDATE REPORTING SCOPE
    # -----------------------------------------------------

    if reporting_scope not in VALID_REPORTING_SCOPES:
        raise ValueError(
            f"Invalid reporting scope: {reporting_scope}"
        )

    if scope_inference not in VALID_SCOPE_INFERENCES:
        raise ValueError(
            f"Invalid scope inference: {scope_inference}"
        )

    # Explicit scope and inferred scope must not conflict.
    if (
        reporting_scope == "consolidated"
        and scope_inference == "probable_standalone"
    ):
        raise ValueError(
            "Scope inference conflicts with confirmed scope."
        )

    if (
        reporting_scope == "standalone"
        and scope_inference == "probable_consolidated"
    ):
        raise ValueError(
            "Scope inference conflicts with confirmed scope."
        )

    # -----------------------------------------------------
    # 5. VALIDATE UNIT
    # -----------------------------------------------------

    if unit_normalized not in VALID_UNITS:
        raise ValueError(
            f"Invalid normalized unit: {unit_normalized}"
        )

    if not isinstance(unit_raw, str) or not unit_raw.strip():
        raise ValueError("Original unit cannot be empty.")

    # -----------------------------------------------------
    # 6. VALIDATE FINANCIAL VALUES
    # -----------------------------------------------------

    if not isinstance(values, dict) or not values:
        raise ValueError(
            "Financial values must be a non-empty dictionary."
        )

    for year, value in values.items():

        if not isinstance(year, str) or not year.strip():
            raise ValueError("Financial year cannot be empty.")

        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f"Invalid financial value for {year}."
            )

    # -----------------------------------------------------
    # 7. VALIDATE PAGE NUMBER
    # -----------------------------------------------------

    if not isinstance(page, int) or page < 1:
        raise ValueError("Page number must be a positive integer.")

    # -----------------------------------------------------
    # 8. VALIDATE RECORD TYPE
    # -----------------------------------------------------

    if record_type not in VALID_RECORD_TYPES:
        raise ValueError(
            f"Invalid record type: {record_type}"
        )

    # -----------------------------------------------------
    # 9. BUILD FINAL RECORD
    # -----------------------------------------------------

    financial_record = {
        "schema_version": "1.0",

        "company": company,
        "document_type": document_type,

        "section": section,
        "subsection": subsection,
        "metric": metric,

        "unit_raw": unit_raw,
        "unit_normalized": unit_normalized,

        "values": values.copy(),

        "reporting_scope": reporting_scope,
        "scope_evidence": scope_evidence,
        "scope_inference": scope_inference,

        "fiscal_year": fiscal_year,

        "source": source,
        "page": page,
        "table_id": table_id,

        "record_type": record_type,
        "extraction_method": extraction_method,
    }

    return financial_record
