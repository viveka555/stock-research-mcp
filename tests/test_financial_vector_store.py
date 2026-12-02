
import pytest

from stock_research.rag import financial_vector_store

from stock_research.rag.financial_vector_store import (
    get_financial_collection,
    generate_financial_record_id,
    financial_record_to_text,
    store_financial_records,
)


# ---------------------------------------------------------
# 1. SAMPLE FINANCIAL RECORD
# ---------------------------------------------------------

sample_record = {
    "schema_version": "1.0",
    "company": "BHEL",
    "document_type": "annual_report",

    "section": "Segment Revenue From Operations",
    "subsection": None,
    "metric": "Power Segment",

    "unit_raw": "I in crore",
    "unit_normalized": "NOT_SPECIFIED",

    "values": {
        "2025-26": "25407",
        "2024-25": "20937",
    },

    "reporting_scope": "not_identified",
    "scope_evidence": "Compared with consolidated segment figures on page 326.",
    "scope_inference": "probable_consolidated",

    "fiscal_year": "2025-26",

    "source": "Annual_Report2025-26.pdf",
    "page": 333,
    "table_id": "BHEL_AR_2025_26_PAGE_333_TABLE_1",

    "record_type": "segment_table",
    "extraction_method": "pdfplumber",
}


# ---------------------------------------------------------
# 2. TEST SEARCHABLE TEXT
# ---------------------------------------------------------

def test_financial_record_to_text():

    document = financial_record_to_text(sample_record)

    assert "BHEL" in document
    assert "Power Segment" in document
    assert "2025-26: 25407" in document
    assert "2024-25: 20937" in document


# ---------------------------------------------------------
# 3. TEST DETERMINISTIC ID
# ---------------------------------------------------------

def test_deterministic_record_id():

    first_id = generate_financial_record_id(
        sample_record
    )

    second_id = generate_financial_record_id(
        sample_record
    )

    assert first_id == second_id


# ---------------------------------------------------------
# 4. TEST FINANCIAL RECORD STORAGE
# ---------------------------------------------------------

def test_store_financial_records(
    tmp_path,
    monkeypatch,
):

    # Use predictable vectors instead of loading BGE.
    def fake_embed_documents(texts):

        return [
            [0.1] * 384
            for text in texts
        ]

    monkeypatch.setattr(
        financial_vector_store,
        "embed_documents",
        fake_embed_documents,
    )

    # Store records in a temporary database.
    total_count = store_financial_records(
        records=[sample_record],
        persist_directory=tmp_path,
    )

    assert total_count == 1

    # Read the stored record.
    collection = get_financial_collection(
        persist_directory=tmp_path
    )

    result = collection.get(
        include=["documents", "metadatas"]
    )

    assert len(result["ids"]) == 1

    assert (
        result["metadatas"][0]["company"]
        == "BHEL"
    )

    assert (
        result["metadatas"][0]["metric"]
        == "Power Segment"
    )

    assert (
        result["metadatas"][0]["reporting_scope"]
        == "not_identified"
    )

    assert "2025-26: 25407" in result["documents"][0]


# ---------------------------------------------------------
# 5. TEST DUPLICATE-SAFE UPSERT
# ---------------------------------------------------------

def test_duplicate_safe_upsert(
    tmp_path,
    monkeypatch,
):

    def fake_embed_documents(texts):

        return [
            [0.1] * 384
            for text in texts
        ]

    monkeypatch.setattr(
        financial_vector_store,
        "embed_documents",
        fake_embed_documents,
    )

    first_count = store_financial_records(
        records=[sample_record],
        persist_directory=tmp_path,
    )

    second_count = store_financial_records(
        records=[sample_record],
        persist_directory=tmp_path,
    )

    assert first_count == 1
    assert second_count == 1


# ---------------------------------------------------------
# 6. TEST EMPTY INPUT
# ---------------------------------------------------------

def test_empty_financial_records(tmp_path):

    with pytest.raises(ValueError):

        store_financial_records(
            records=[],
            persist_directory=tmp_path,
        )



# ---------------------------------------------------------
# 7. TEST UPDATE OF EXISTING FINANCIAL RECORD
# ---------------------------------------------------------

def test_updated_financial_value_replaces_existing_record(
    tmp_path,
    monkeypatch,
):

    # Use predictable embeddings for isolated testing.
    def fake_embed_documents(texts):

        return [
            [0.1] * 384
            for text in texts
        ]

    monkeypatch.setattr(
        financial_vector_store,
        "embed_documents",
        fake_embed_documents,
    )

    # Step 1: Store the original financial record.
    original_count = store_financial_records(
        records=[sample_record],
        persist_directory=tmp_path,
    )

    # Step 2: Create a revised record with a changed value.
    updated_record = sample_record.copy()

    updated_record["values"] = {
        **sample_record["values"],
        "2025-26": "27500",
    }

    # Step 3: Store the updated record.
    updated_count = store_financial_records(
        records=[updated_record],
        persist_directory=tmp_path,
    )

    # Step 4: Connect to the same collection.
    collection = get_financial_collection(
        persist_directory=tmp_path
    )

    # Step 5: Retrieve the stored record.
    result = collection.get(
        include=["documents", "metadatas"]
    )

    # Step 6: Verify the existing record was updated.
    assert original_count == 1
    assert updated_count == 1
    assert len(result["ids"]) == 1

    # The updated financial value must be present.
    assert "2025-26: 27500" in result["documents"][0]

    # The old value must no longer be present.
    assert "2025-26: 25407" not in result["documents"][0]
