
import pytest

from stock_research.rag.financial_schema import (
    create_financial_record,
)


# ---------------------------------------------------------
# 1. REUSABLE SAMPLE FINANCIAL RECORD
# ---------------------------------------------------------

def get_sample_record():
    return create_financial_record(
        company="BHEL",
        document_type="annual_report",

        section="Segment Revenue From Operations",
        subsection=None,
        metric="Power Segment",

        unit_raw="I in crore",
        unit_normalized="INR_CRORE",

        values={
            "2025-26": "25407",
            "2024-25": "20937",
            "2023-24": "18436",
        },

        reporting_scope="not_identified",
        scope_evidence=None,
        scope_inference="probable_consolidated",

        fiscal_year="2025-26",

        source="Annual_Report2025-26.pdf",
        page=333,
        table_id="BHEL_AR_2025_26_PAGE_333_TABLE_1",

        record_type="segment_table",
        extraction_method="pdfplumber",
    )


# ---------------------------------------------------------
# 2. TEST RECORD CREATION
# ---------------------------------------------------------

def test_financial_record_creation():

    record = get_sample_record()

    assert record["company"] == "BHEL"
    assert record["metric"] == "Power Segment"
    assert record["unit_normalized"] == "INR_CRORE"


# ---------------------------------------------------------
# 3. TEST FINANCIAL VALUES
# ---------------------------------------------------------

def test_financial_values():

    record = get_sample_record()

    assert record["values"]["2025-26"] == "25407"
    assert record["values"]["2024-25"] == "20937"


# ---------------------------------------------------------
# 4. TEST REPORTING SCOPE
# ---------------------------------------------------------

def test_reporting_scope():

    record = get_sample_record()

    assert record["reporting_scope"] == "not_identified"
    assert record["scope_inference"] == "probable_consolidated"


# ---------------------------------------------------------
# 5. TEST INVALID REPORTING SCOPE
# ---------------------------------------------------------

def test_invalid_reporting_scope():

    with pytest.raises(ValueError):

        create_financial_record(
            company="BHEL",
            document_type="annual_report",
            section="Revenue",
            metric="Total Revenue",
            unit_raw="INR crore",
            unit_normalized="INR_CRORE",
            values={"2025-26": "33782"},
            reporting_scope="unknown_scope",
            scope_evidence=None,
            scope_inference="unknown",
            fiscal_year="2025-26",
            source="annual_report.pdf",
            page=296,
            table_id="BHEL_PAGE_296",
            record_type="financial_table",
            extraction_method="pdfplumber",
        )


# ---------------------------------------------------------
# 6. TEST INVALID PAGE NUMBER
# ---------------------------------------------------------

def test_invalid_page_number():

    with pytest.raises(ValueError):

        create_financial_record(
            company="BHEL",
            document_type="annual_report",
            section="Revenue",
            metric="Total Revenue",
            unit_raw="INR crore",
            unit_normalized="INR_CRORE",
            values={"2025-26": "33782"},
            reporting_scope="consolidated",
            scope_evidence="Financial Statements (CFS)",
            scope_inference="unknown",
            fiscal_year="2025-26",
            source="annual_report.pdf",
            page=0,
            table_id="BHEL_PAGE_296",
            record_type="financial_table",
            extraction_method="pdfplumber",
        )
