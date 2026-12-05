
import hashlib
import json
from pathlib import Path
from typing import Any

import chromadb

from stock_research.rag.embeddings import embed_documents


# ---------------------------------------------------------
# 1. COLLECTION CONFIGURATION
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[3]

CHROMA_DB_PATH = PROJECT_ROOT / "data" / "chroma_db"

FINANCIAL_COLLECTION_NAME = (
    "stock_research_financial_records"
)

BATCH_SIZE = 100


# ---------------------------------------------------------
# 2. CREATE OR CONNECT TO FINANCIAL COLLECTION
# ---------------------------------------------------------

def get_financial_collection(
    persist_directory: str | Path | None = None,
):
    """
    Connect to the financial ChromaDB collection.

    A custom directory can be supplied for isolated tests.
    """

    db_path = Path(
        persist_directory
        if persist_directory is not None
        else CHROMA_DB_PATH
    )

    client = chromadb.PersistentClient(
        path=str(db_path)
    )

    collection = client.get_or_create_collection(
        name=FINANCIAL_COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )

    return collection


# ---------------------------------------------------------
# 3. CONVERT A FINANCIAL RECORD INTO SEARCHABLE TEXT
# ---------------------------------------------------------

def financial_record_to_text(
    record: dict[str, Any],
) -> str:
    """
    Convert a financial record into descriptive searchable text.
    """

    financial_year_values = []

    for year, value in record["values"].items():

        financial_year_values.append(
            f"{year}: {value}"
        )

    values_text = "; ".join(financial_year_values)

    searchable_text = (
        f"Company: {record['company']}. "
        f"Document type: {record['document_type']}. "
        f"Financial section: {record['section']}. "
        f"Subsection: {record.get('subsection') or 'Not specified'}. "
        f"Financial metric: {record['metric']}. "
        f"Unit: {record['unit_raw']}. "
        f"Normalized unit: {record['unit_normalized']}. "
        f"Financial values: {values_text}. "
        f"Reporting scope: {record['reporting_scope']}. "
        f"Scope inference: {record['scope_inference']}. "
        f"Fiscal year of report: {record['fiscal_year']}. "
        f"Source: {record['source']}. "
        f"PDF page: {record['page']}."
    )

    return searchable_text


# ---------------------------------------------------------
# 4. GENERATE A DETERMINISTIC RECORD ID
# ---------------------------------------------------------

def generate_financial_record_id(
    record: dict[str, Any],
) -> str:
    """
    Generate a stable ID from the financial record's identity.
    
    The ID remains unchanged when financial values are updated.
    """

    identity_data = {
        "company": record["company"],
        "source": record["source"],
        "page": record["page"],
        "table_id": record["table_id"],
        "section": record["section"],
        "subsection": record.get("subsection"),
        "metric": record["metric"],
    }

    identity_text = json.dumps(
        identity_data,
        sort_keys=True,
        ensure_ascii=False,
    )

    record_hash = hashlib.sha256(
        identity_text.encode("utf-8")
    ).hexdigest()

    return f"financial_{record_hash}"


# ---------------------------------------------------------
# 5. PREPARE CHROMADB METADATA
# ---------------------------------------------------------

def prepare_financial_metadata(
    record: dict[str, Any],
) -> dict[str, str | int]:
    """
    Flatten financial metadata into ChromaDB-compatible
    scalar values.

    Nested dictionaries such as financial year values
    remain in document text, not ChromaDB metadata.
    """

    metadata = {
        "company": record["company"],
        "document_type": record["document_type"],
        "section": record["section"],
        "subsection": record.get("subsection") or "",
        "metric": record["metric"],
        # Store a normalized metric for case-insensitive filtering.
        "metric_normalized": record["metric"].strip().casefold(),
        "unit_raw": record["unit_raw"],
        "unit_normalized": record["unit_normalized"],
        "reporting_scope": record["reporting_scope"],
        "scope_inference": record["scope_inference"],
        "scope_evidence": record.get("scope_evidence") or "",
        "fiscal_year": record["fiscal_year"],
        "source": record["source"],
        "page": record["page"],
        "table_id": record["table_id"],
        "record_type": record["record_type"],
    }

    return metadata


# ---------------------------------------------------------
# 6. STORE FINANCIAL RECORDS IN CHROMADB
# ---------------------------------------------------------

def store_financial_records(
    records: list[dict[str, Any]],
    persist_directory: str | Path | None = None,
) -> int:
    """
    Generate embeddings and upsert financial records
    into the separate financial ChromaDB collection.

    Returns the total number of records in the collection.
    """

    if not records:
        raise ValueError(
            "No financial records supplied."
        )

    collection = get_financial_collection(
        persist_directory=persist_directory
    )

    for start_index in range(
        0,
        len(records),
        BATCH_SIZE,
    ):

        batch_records = records[
            start_index:start_index + BATCH_SIZE
        ]

        ids = []
        documents = []
        metadatas = []

        # Prepare each record for ChromaDB.
        for record in batch_records:

            ids.append(
                generate_financial_record_id(record)
            )

            documents.append(
                financial_record_to_text(record)
            )

            metadatas.append(
                prepare_financial_metadata(record)
            )

        # Generate embeddings for the batch.
        embeddings = embed_documents(documents)

        # Store or update records using stable IDs.
        collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )

    return collection.count()


# ---------------------------------------------------------
# 7. GET FINANCIAL COLLECTION COUNT
# ---------------------------------------------------------

def get_financial_record_count(
    persist_directory: str | Path | None = None,
) -> int:

    collection = get_financial_collection(
        persist_directory=persist_directory
    )

    return collection.count()
