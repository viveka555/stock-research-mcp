
from stock_research.rag.document_loader import load_pdf_document
from stock_research.rag.chunker import create_document_chunks
from stock_research.rag.embeddings import embed_documents
from stock_research.rag.vector_store import (
    store_documents,
    get_collection_count,
)


# Step 1: Load the BHEL annual report.
documents = load_pdf_document(
    pdf_path="data/raw/BHEL/Annual_Report2025-26.pdf",
    company="BHEL",
    document_type="annual_report",
    fiscal_year="FY2025-26",
)

# Step 2: Generate chunks.
chunks = create_document_chunks(documents)

# Step 3: Extract chunk text.
chunk_texts = [
    chunk["page_content"] for chunk in chunks
]

# Step 4: Generate embeddings.
embeddings = embed_documents(chunk_texts)

# Step 5: Store chunks and embeddings in ChromaDB.
total_records = store_documents(
    chunks=chunks,
    embeddings=embeddings,
)

# Step 6: Verify the database record count.
print("\nTotal records stored:", total_records)

print(
    "Verified collection count:",
    get_collection_count(),
)
