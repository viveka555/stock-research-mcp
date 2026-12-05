
from typing import Any

from stock_research.rag.embeddings import embed_query

from stock_research.rag.financial_vector_store import (
    get_financial_collection,
)


def retrieve_financial_records(
    query: str,
    top_k: int = 5,
    company: str | None = None,
    fiscal_year: str | None = None,
    reporting_scope: str | None = None,
    metric: str | None = None,
) -> list[dict[str, Any]]:
    """
    Retrieve relevant financial records from ChromaDB.

    Supports semantic search and metadata filtering.
    """

    # -----------------------------------------------------
    # 1. VALIDATE INPUT
    # -----------------------------------------------------

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    # -----------------------------------------------------
    # 2. CONNECT TO FINANCIAL COLLECTION
    # -----------------------------------------------------

    collection = get_financial_collection()

    # Avoid querying an empty collection.
    total_records = collection.count()

    if total_records == 0:
        return []

    # -----------------------------------------------------
    # 3. GENERATE QUERY EMBEDDING
    # -----------------------------------------------------

    query_embedding = embed_query(query)

    # -----------------------------------------------------
    # 4. BUILD METADATA FILTERS
    # -----------------------------------------------------

    filters = {}

    if company:
        filters["company"] = company

    if fiscal_year:
        filters["fiscal_year"] = fiscal_year

    if reporting_scope:
        filters["reporting_scope"] = reporting_scope

    if metric:
        filters["metric_normalized"] = metric.strip().casefold()

    # ChromaDB uses $and when multiple conditions exist.
    where_filter = None

    if len(filters) == 1:
        key = list(filters.keys())[0]
        value = filters[key]

        where_filter = {
            key: value
        }

    elif len(filters) > 1:
        conditions = []

        for key, value in filters.items():

            conditions.append({
                key: value
            })

        where_filter = {
            "$and": conditions
        }

    # -----------------------------------------------------
    # 5. SEARCH FINANCIAL RECORDS
    # -----------------------------------------------------

    search_arguments = {
        "query_embeddings": [query_embedding],
        "n_results": min(top_k, total_records),
        "include": [
            "documents",
            "metadatas",
            "distances",
        ],
    }

    if where_filter is not None:
        search_arguments["where"] = where_filter

    search_results = collection.query(
        **search_arguments
    )

    # -----------------------------------------------------
    # 6. FORMAT RETRIEVED RESULTS
    # -----------------------------------------------------

    retrieved_records = []

    for index in range(
        len(search_results["documents"][0])
    ):

        record = {
            "content": search_results["documents"][0][index],
            "metadata": search_results["metadatas"][0][index],
            "distance": search_results["distances"][0][index],
        }

        retrieved_records.append(record)

    return retrieved_records
