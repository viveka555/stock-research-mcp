
import pytest

from stock_research.rag import financial_retriever

from stock_research.rag.financial_retriever import (
    retrieve_financial_records,
)


# ---------------------------------------------------------
# 1. SAMPLE FINANCIAL RECORDS
# ---------------------------------------------------------

sample_records = [
    {
        "id": "record_1",
        "document": (
            "Company: BHEL. "
            "Financial metric: Current ratio. "
            "Unit: Ratio. "
            "2025-26: 1.59. "
            "2024-25: 1.51."
        ),
        "metadata": {
            "company": "BHEL",
            "fiscal_year": "2025-26",
            "metric": "Current ratio",
            "reporting_scope": "not_identified",
            "record_type": "financial_ratio",
        },
    },
    {
        "id": "record_2",
        "document": (
            "Company: BHEL. "
            "Financial metric: Power Segment. "
            "Unit: I in crore. "
            "2025-26: 25407. "
            "2024-25: 20937."
        ),
        "metadata": {
            "company": "BHEL",
            "fiscal_year": "2025-26",
            "metric": "Power Segment",
            "reporting_scope": "not_identified",
            "record_type": "segment_table",
        },
    },
    {
        "id": "record_3",
        "document": (
            "Company: BHEL. "
            "Financial metric: Current ratio. "
            "Unit: Ratio. "
            "2024-25: 1.51."
        ),
        "metadata": {
            "company": "BHEL",
            "fiscal_year": "2024-25",
            "metric": "Current ratio",
            "reporting_scope": "not_identified",
            "record_type": "financial_ratio",
        },
    },
]


# ---------------------------------------------------------
# 2. FAKE EMBEDDING
# ---------------------------------------------------------

def fake_embed_query(query):

    return [0.1] * 384


# ---------------------------------------------------------
# 3. CREATE TEMPORARY CHROMADB COLLECTION
# ---------------------------------------------------------

@pytest.fixture
def financial_collection(
    tmp_path,
    monkeypatch,
):

    # Use a separate temporary ChromaDB database.
    collection = (
        financial_retriever
        .get_financial_collection(tmp_path)
    )

    # Insert predictable test embeddings.
    embeddings = [
        [0.1] * 384
        for record in sample_records
    ]

    collection.add(
        ids=[
            record["id"]
            for record in sample_records
        ],
        documents=[
            record["document"]
            for record in sample_records
        ],
        metadatas=[
            record["metadata"]
            for record in sample_records
        ],
        embeddings=embeddings,
    )

    # Mock query embedding.
    monkeypatch.setattr(
        financial_retriever,
        "embed_query",
        fake_embed_query,
    )

    # IMPORTANT:
    # Make the retriever use the temporary collection,
    # not the real persistent ChromaDB collection.
    def get_test_collection(*args, **kwargs):
        return collection

    monkeypatch.setattr(
        financial_retriever,
        "get_financial_collection",
        get_test_collection,
    )

    return collection


# ---------------------------------------------------------
# 4. TEST BASIC FINANCIAL RETRIEVAL
# ---------------------------------------------------------

def test_retrieve_financial_records(
    financial_collection,
):

    results = retrieve_financial_records(
        query="BHEL financial metrics",
        top_k=2,
    )

    assert len(results) == 2

    assert "content" in results[0]

    assert "metadata" in results[0]

    assert "distance" in results[0]


# ---------------------------------------------------------
# 5. TEST COMPANY FILTER
# ---------------------------------------------------------

def test_company_filter(
    financial_collection,
):

    results = retrieve_financial_records(
        query="BHEL current ratio",
        company="BHEL",
        top_k=5,
    )

    assert len(results) == 3

    for result in results:

        assert (
            result["metadata"]["company"]
            == "BHEL"
        )


# ---------------------------------------------------------
# 6. TEST FISCAL YEAR FILTER
# ---------------------------------------------------------

def test_fiscal_year_filter(
    financial_collection,
):

    results = retrieve_financial_records(
        query="BHEL current ratio",
        fiscal_year="2025-26",
        top_k=5,
    )

    assert len(results) == 2

    for result in results:

        assert (
            result["metadata"]["fiscal_year"]
            == "2025-26"
        )


# ---------------------------------------------------------
# 7. TEST METRIC FILTER
# ---------------------------------------------------------

def test_metric_filter(
    financial_collection,
):

    results = retrieve_financial_records(
        query="current ratio",
        metric="Current ratio",
        top_k=5,
    )

    assert len(results) == 2

    for result in results:

        assert (
            result["metadata"]["metric"]
            == "Current ratio"
        )


# ---------------------------------------------------------
# 8. TEST MULTIPLE METADATA FILTERS
# ---------------------------------------------------------

def test_multiple_metadata_filters(
    financial_collection,
):

    results = retrieve_financial_records(
        query="BHEL current ratio",
        company="BHEL",
        fiscal_year="2025-26",
        metric="Current ratio",
        top_k=5,
    )

    assert len(results) == 1

    assert (
        results[0]["metadata"]["metric"]
        == "Current ratio"
    )

    assert (
        results[0]["metadata"]["fiscal_year"]
        == "2025-26"
    )


# ---------------------------------------------------------
# 9. TEST REPORTING SCOPE FILTER
# ---------------------------------------------------------

def test_reporting_scope_filter(
    financial_collection,
):

    results = retrieve_financial_records(
        query="BHEL current ratio",
        reporting_scope="not_identified",
        top_k=5,
    )

    assert len(results) == 3


# ---------------------------------------------------------
# 10. TEST EMPTY QUERY
# ---------------------------------------------------------

def test_empty_query():

    with pytest.raises(ValueError):

        retrieve_financial_records(
            query="",
        )


# ---------------------------------------------------------
# 11. TEST INVALID TOP K
# ---------------------------------------------------------

def test_invalid_top_k():

    with pytest.raises(ValueError):

        retrieve_financial_records(
            query="BHEL current ratio",
            top_k=0,
        )


# ---------------------------------------------------------
# 12. TEST EMPTY COLLECTION
# ---------------------------------------------------------


def test_empty_collection(
    tmp_path,
    monkeypatch,
):

    # Create a separate empty ChromaDB collection.
    collection = (
        financial_retriever
        .get_financial_collection(tmp_path)
    )

    # Mock query embedding.
    monkeypatch.setattr(
        financial_retriever,
        "embed_query",
        fake_embed_query,
    )

    # Ensure retrieval uses this empty collection.
    def get_empty_collection(*args, **kwargs):
        return collection

    monkeypatch.setattr(
        financial_retriever,
        "get_financial_collection",
        get_empty_collection,
    )

    results = retrieve_financial_records(
        query="BHEL current ratio",
    )

    assert results == []
