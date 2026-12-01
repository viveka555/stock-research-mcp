
from stock_research.rag.document_loader import load_pdf_document
from stock_research.rag.chunker import create_document_chunks


# Step 1: Extract text from the BHEL annual report.
documents = load_pdf_document(
    pdf_path="data/raw/BHEL/Annual_Report2025-26.pdf",
    company="BHEL",
    document_type="annual_report",
    fiscal_year="FY2025-26",
)

# Step 2: Split the extracted pages into chunks.
chunks = create_document_chunks(documents)

# Step 3: Display total extracted pages.
print("Total pages:", len(documents))

# Step 4: Display total generated chunks.
print("Total chunks:", len(chunks))

# Step 5: Display first chunk metadata.
print("\nFirst chunk metadata:")
print(chunks[0]["metadata"])

# Step 6: Display first chunk text.
print("\nFirst chunk text:")
print(chunks[0]["page_content"][:500])

# Step 7: Display average chunk size in characters.
average_size = sum(
    len(chunk["page_content"]) for chunk in chunks
) / len(chunks)

print("\nAverage chunk size:", round(average_size, 2))
