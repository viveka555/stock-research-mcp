
from stock_research.rag.financial_record_builder import (
    build_financial_records,
)


# ---------------------------------------------------------
# 1. SAMPLE NORMALIZED ROWS
# ---------------------------------------------------------

normalized_rows = [

    {
        "section": "Balance Sheet Ratios",
        "subsection": None,
        "metric": "Current ratio",
        "unit": "Ratio",
        "values": {
            "2025-26": "1.59",
            "2024-25": "1.51",
            "2023-24": "1.37",
            "2022-23": "1.24",
            "2021-22": "1.30",
        },
    },

    {
        "section": "Segment Revenue From Operations",
        "subsection": None,
        "metric": "Power Segment",
        "unit": "I in crore",
        "values": {
            "2025-26": "25407",
            "2024-25": "20937",
            "2023-24": "18436",
            "2022-23": "18496",
            "2021-22": "16206",
        },
    },
]


# ---------------------------------------------------------
# 2. BUILD VALIDATED RECORDS
# ---------------------------------------------------------

records = build_financial_records(
    normalized_rows=normalized_rows,
    company="BHEL",
    fiscal_year="2025-26",
    source="Annual_Report2025-26.pdf",
    page=333,
    table_id="BHEL_AR_2025_26_PAGE_333_TABLE_1",
)


# ---------------------------------------------------------
# 3. DISPLAY RESULTS
# ---------------------------------------------------------

for record in records:

    print("\n------------------------------")
    print("METRIC:", record["metric"])
    print("UNIT:", record["unit_normalized"])
    print("VALUES:", record["values"])
    print("SCOPE:", record["reporting_scope"])
    print("INFERENCE:", record["scope_inference"])


# ---------------------------------------------------------
# 4. VALIDATE RESULTS
# ---------------------------------------------------------

assert len(records) == 2

assert records[0]["unit_normalized"] == "RATIO"

assert records[1]["unit_normalized"] == "NOT_SPECIFIED"

assert records[0]["scope_inference"] == "unknown"

assert records[1]["scope_inference"] == "probable_consolidated"

print("\nAll financial record builder checks passed!")
