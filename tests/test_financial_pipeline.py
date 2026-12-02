
from pathlib import Path

import pytest

from stock_research.rag.financial_table_normalizer import (
    normalize_financial_table,
)

from stock_research.rag.financial_record_builder import (
    build_financial_records,
)


# ---------------------------------------------------------
# 1. TEST CONFIGURATION
# ---------------------------------------------------------

PDF_PATH = Path(
    "data/raw/BHEL/Annual_Report2025-26.pdf"
)

PAGE_NUMBER = 333

COMPANY = "BHEL"

FISCAL_YEAR = "2025-26"

TABLE_ID = "BHEL_AR_2025_26_PAGE_333_TABLE_1"


# ---------------------------------------------------------
# 2. LOAD AND PROCESS THE FINANCIAL TABLE
# ---------------------------------------------------------

@pytest.fixture(scope="module")
def financial_records():

    # Extract and normalize the PDF table.
    normalized_rows = normalize_financial_table(
        pdf_path=PDF_PATH,
        target_page=PAGE_NUMBER,
    )

    # Convert normalized rows into validated records.
    records = build_financial_records(
        normalized_rows=normalized_rows,
        company=COMPANY,
        fiscal_year=FISCAL_YEAR,
        source=PDF_PATH.name,
        page=PAGE_NUMBER,
        table_id=TABLE_ID,
    )

    return records


# ---------------------------------------------------------
# 3. TEST TOTAL RECORD COUNT
# ---------------------------------------------------------

def test_total_financial_records(financial_records):

    assert len(financial_records) == 14


# ---------------------------------------------------------
# 4. TEST COMPANY AND DOCUMENT METADATA
# ---------------------------------------------------------

def test_document_metadata(financial_records):

    for record in financial_records:

        assert record["company"] == "BHEL"

        assert record["fiscal_year"] == "2025-26"

        assert record["source"] == PDF_PATH.name

        assert record["page"] == 333

        assert record["table_id"] == TABLE_ID


# ---------------------------------------------------------
# 5. TEST CURRENT RATIO
# ---------------------------------------------------------

def test_current_ratio(financial_records):

    current_ratio = next(
        record
        for record in financial_records
        if record["metric"] == "Current ratio"
    )

    assert current_ratio["unit_normalized"] == "RATIO"

    assert current_ratio["values"]["2025-26"] == "1.59"

    assert current_ratio["values"]["2024-25"] == "1.51"


# ---------------------------------------------------------
# 6. TEST POWER SEGMENT REVENUE
# ---------------------------------------------------------

def test_power_segment_revenue(financial_records):

    power_segment = next(
        record
        for record in financial_records
        if record["metric"] == "Power Segment"
        and record["section"] == "Segment Revenue From Operations"
    )

    assert power_segment["values"]["2025-26"] == "25407"

    assert power_segment["values"]["2024-25"] == "20937"

    assert (
        power_segment["scope_inference"]
        == "probable_consolidated"
    )


# ---------------------------------------------------------
# 7. TEST SEGMENT SHARE SUBSECTION
# ---------------------------------------------------------

def test_segment_share_subsection(financial_records):

    power_share = next(
        record
        for record in financial_records
        if record["metric"] == "Power Segment"
        and record["subsection"] == "Segment Share"
    )

    assert power_share["unit_normalized"] == "PERCENTAGE"

    assert power_share["values"]["2025-26"] == "75"


# ---------------------------------------------------------
# 8. TEST FINANCIAL VALUES ARE PRESERVED
# ---------------------------------------------------------

def test_financial_values_are_strings(financial_records):

    for record in financial_records:

        for value in record["values"].values():

            assert isinstance(value, str)

            assert value.strip() != ""


# ---------------------------------------------------------
# 9. TEST REPORTING SCOPE IS NOT FABRICATED
# ---------------------------------------------------------

def test_reporting_scope(financial_records):

    for record in financial_records:

        assert record["reporting_scope"] == "not_identified"

    current_ratio = next(
        record
        for record in financial_records
        if record["metric"] == "Current ratio"
    )

    assert current_ratio["scope_inference"] == "unknown"
