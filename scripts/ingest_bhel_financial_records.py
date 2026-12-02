
from pathlib import Path

import chromadb

from stock_research.rag.financial_table_normalizer import (
    normalize_financial_table,
)

from stock_research.rag.financial_record_builder import (
    build_financial_records,
)

from stock_research.rag.financial_vector_store import (
    CHROMA_DB_PATH,
    generate_financial_record_id,
    get_financial_collection,
    store_financial_records,
)


# ---------------------------------------------------------
# 1. PROJECT CONFIGURATION
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

PDF_PATH = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "BHEL"
    / "Annual_Report2025-26.pdf"
)

TARGET_PAGE = 333

COMPANY = "BHEL"

FISCAL_YEAR = "2025-26"

TABLE_ID = "BHEL_AR_2025_26_PAGE_333_TABLE_1"

SOURCE = PDF_PATH.name


# ---------------------------------------------------------
# 2. CHECK THE SOURCE PDF
# ---------------------------------------------------------

if not PDF_PATH.exists():
    raise FileNotFoundError(
        f"Annual report not found: {PDF_PATH}"
    )

print("\nPDF found successfully.")


# ---------------------------------------------------------
# 3. NORMALIZE THE FINANCIAL TABLE
# ---------------------------------------------------------

normalized_rows = normalize_financial_table(
    pdf_path=PDF_PATH,
    target_page=TARGET_PAGE,
)

print("\nFinancial table normalization completed.")

print(
    "Normalized financial rows:",
    len(normalized_rows),
)


# ---------------------------------------------------------
# 4. BUILD VALIDATED FINANCIAL RECORDS
# ---------------------------------------------------------

financial_records = build_financial_records(
    normalized_rows=normalized_rows,
    company=COMPANY,
    fiscal_year=FISCAL_YEAR,
    source=SOURCE,
    page=TARGET_PAGE,
    table_id=TABLE_ID,
)

print(
    "Validated financial records:",
    len(financial_records),
)


# ---------------------------------------------------------
# 5. DISPLAY A FEW RECORDS BEFORE INGESTION
# ---------------------------------------------------------

print("\nFinancial record preview:\n")

for record in financial_records[:3]:

    print("Metric:", record["metric"])

    print("Values:", record["values"])

    print("Unit:", record["unit_raw"])

    print("Reporting scope:", record["reporting_scope"])

    print("-" * 50)


# ---------------------------------------------------------
# 6. CHECK EXISTING COLLECTION COUNTS
# ---------------------------------------------------------

client = chromadb.PersistentClient(
    path=str(CHROMA_DB_PATH)
)

narrative_collection = client.get_collection(
    name="stock_research_documents"
)

narrative_count_before = narrative_collection.count()

financial_collection = get_financial_collection()

financial_count_before = financial_collection.count()

print("\nExisting database information:")

print(
    "Narrative collection records:",
    narrative_count_before,
)

print(
    "Financial collection records before ingestion:",
    financial_count_before,
)


# ---------------------------------------------------------
# 7. REQUIRE EXPLICIT INGESTION CONFIRMATION
# ---------------------------------------------------------

print("\nThis operation will write financial records to ChromaDB.")

confirmation = input(
    "\nType INGEST BHEL FINANCIAL RECORDS to continue: "
)

if confirmation != "INGEST BHEL FINANCIAL RECORDS":

    print("\nIngestion cancelled. No records were written.")

else:

    # -----------------------------------------------------
    # 8. STORE FINANCIAL RECORDS
    # -----------------------------------------------------

    total_count = store_financial_records(
        records=financial_records,
    )

    print("\nFinancial ingestion completed.")

    print(
        "Total financial collection records:",
        total_count,
    )

    # -----------------------------------------------------
    # 9. VERIFY INGESTED RECORDS
    # -----------------------------------------------------

    record_ids = [
        generate_financial_record_id(record)
        for record in financial_records
    ]

    stored_records = financial_collection.get(
        ids=record_ids,
        include=["documents", "metadatas"],
    )

    print(
        "Expected records:",
        len(financial_records),
    )

    print(
        "Records retrieved:",
        len(stored_records["ids"]),
    )

    assert len(stored_records["ids"]) == len(financial_records), (
        "Financial ingestion verification failed."
    )

    # -----------------------------------------------------
    # 10. VERIFY NARRATIVE COLLECTION IS UNCHANGED
    # -----------------------------------------------------

    narrative_count_after = narrative_collection.count()

    print(
        "\nNarrative collection before:",
        narrative_count_before,
    )

    print(
        "Narrative collection after:",
        narrative_count_after,
    )

    assert narrative_count_before == narrative_count_after, (
        "Narrative collection count changed unexpectedly."
    )

    print("\nAll ingestion verification checks passed.")
