
from pathlib import Path
from typing import Any

import chromadb


# Find the project root directory.
PROJECT_ROOT = Path(__file__).resolve().parents[3]

# Define the persistent ChromaDB storage location.
CHROMA_DB_PATH = PROJECT_ROOT / "data" / "chroma_db"

# Define the collection name.
COLLECTION_NAME = "stock_research_documents"


def get_chroma_collection():
    """
    Connect to persistent ChromaDB and get the collection.
    """

    # Create a persistent ChromaDB client.
    client = chromadb.PersistentClient(
        path=str(CHROMA_DB_PATH)
    )

    # Get the existing collection or create it.
    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={
            "hnsw:space": "cosine"
        },
    )

    return collection


def store_documents(
    chunks: list[dict[str, Any]],
    embeddings: list[list[float]],
) -> int:
    """
    Store document chunks and their embeddings in ChromaDB.

    Uses deterministic IDs so repeated ingestion updates
    existing records instead of creating duplicates.
    """

    # Check whether chunk and embedding counts match.
    if len(chunks) != len(embeddings):
        raise ValueError(
            "Number of chunks and embeddings must match."
        )

    if not chunks:
        raise ValueError("No document chunks supplied.")

    # Get the ChromaDB collection.
    collection = get_chroma_collection()

    batch_size = 100

    # Process records in batches.
    for start_index in range(0, len(chunks), batch_size):

        end_index = start_index + batch_size

        batch_chunks = chunks[start_index:end_index]
        batch_embeddings = embeddings[start_index:end_index]

        ids = []
        documents = []
        metadatas = []

        # Prepare each record for ChromaDB.
        for chunk in batch_chunks:

            metadata = chunk["metadata"]

            # Build a stable ID using document information.
            document_id = (
                f"{metadata['company']}_"
                f"{metadata['fiscal_year']}_"
                f"{metadata['source']}_"
                f"page{metadata['page']}_"
                f"chunk{metadata['chunk_index']}"
            )

            ids.append(document_id)
            documents.append(chunk["page_content"])
            metadatas.append(metadata)

        # Insert or update the records.
        collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=batch_embeddings,
            metadatas=metadatas,
        )

    return collection.count()


def get_collection_count() -> int:
    """
    Return the total number of records in ChromaDB.
    """

    collection = get_chroma_collection()

    return collection.count()
