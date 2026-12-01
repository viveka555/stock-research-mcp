
from stock_research.rag.document_loader import load_pdf_document
from stock_research.rag.chunker import create_document_chunks
from stock_research.rag.embeddings import (
    embed_documents,
    embed_query,
)


# Step 1: Load the BHEL annual report.
documents = load_pdf_document(
    pdf_path="data/raw/BHEL/Annual_Report2025-26.pdf",
    company="BHEL",
    document_type="annual_report",
    fiscal_year="FY2025-26",
)

# Step 2: Generate text chunks.
chunks = create_document_chunks(documents)

# Step 3: Extract the text from every chunk.
chunk_texts = [
    chunk["page_content"] for chunk in chunks
]

# Step 4: Generate document embeddings.
document_embeddings = embed_documents(chunk_texts)

# Step 5: Generate an embedding for a question.
query = "What are BHEL's major business segments?"

query_embedding = embed_query(query)

# Step 6: Display the results.
print("\nTotal chunks:", len(chunks))

print(
    "Total document embeddings:",
    len(document_embeddings),
)

print(
    "Dimensions of first embedding:",
    len(document_embeddings[0]),
)

print(
    "Dimensions of query embedding:",
    len(query_embedding),
)

print(
    "\nFirst 5 embedding values:",
    document_embeddings[0][:5],
)
