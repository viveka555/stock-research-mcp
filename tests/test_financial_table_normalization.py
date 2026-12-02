
from pathlib import Path

from stock_research.rag.financial_table_normalizer import (
    normalize_financial_table,
)

from stock_research.rag.financial_record_builder import (
    build_financial_records,
)


# ---------------------------------------------------------
# 1. DOCUMENT CONFIGURATION
# ---------------------------------------------------------

pdf_path = Path(
    "data/raw/BHEL/Annual_Report2025-26.pdf"
)

target_page = 333

company = "BHEL"
fiscal_year = "2025-26"

table_id = (
    "BHEL_AR_2025_26_PAGE_333_TABLE_1"
)


# ---------------------------------------------------------
# 2. EXTRACT AND NORMALIZE THE PDF TABLE
# ---------------------------------------------------------

normalized_rows = normalize_financial_table(
    pdf_path=pdf_path,
    target_page=target_page,
)

print(
    "\nTOTAL NORMALIZED ROWS:",
    len(normalized_rows),
)


# ---------------------------------------------------------
# 3. BUILD VALIDATED FINANCIAL RECORDS
# ---------------------------------------------------------

financial_records = build_financial_records(
    normalized_rows=normalized_rows,
    company=company,
    fiscal_year=fiscal_year,
    source=pdf_path.name,
    page=target_page,
    table_id=table_id,
)


# ---------------------------------------------------------
# 4. DISPLAY THE VALIDATED RECORDS
# ---------------------------------------------------------

print(
    "\nTOTAL VALIDATED RECORDS:",
    len(financial_records),
)

for record in financial_records:

    print("\n" + "=" * 60)

    print("SECTION:", record["section"])
    print("SUBSECTION:", record["subsection"])
    print("METRIC:", record["metric"])

    print("RAW UNIT:", record["unit_raw"])
    print("NORMALIZED UNIT:", record["unit_normalized"])

    print("VALUES:", record["values"])

    print("REPORTING SCOPE:", record["reporting_scope"])
    print("SCOPE INFERENCE:", record["scope_inference"])

    print("SOURCE:", record["source"])
    print("PAGE:", record["page"])


# ---------------------------------------------------------
# 5. BASIC PIPELINE VALIDATION
# ---------------------------------------------------------

assert len(normalized_rows) == 14

assert len(financial_records) == 14

assert all(
    record["company"] == "BHEL"
    for record in financial_records
)

assert all(
    record["page"] == 333
    for record in financial_records
)

assert all(
    isinstance(record["values"], dict)
    and len(record["values"]) > 0
    for record in financial_records
)

print(
    "\nAll financial extraction and record "
    "builder checks passed!"
)
