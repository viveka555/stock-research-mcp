
from stock_research.rag.document_loader import load_pdf_document

# Load the BEL annual report.
documents = load_pdf_document(
    pdf_path="data/raw/BHEL/Annual_Report2025-26.pdf",
    company="BHEL",
    document_type="annual_report",
    fiscal_year="FY2025-26",
)

# Display the total number of pages extracted.
print("Total extracted pages:", len(documents))

# Display the first page's metadata.
print("\nFirst page metadata:")
print(documents[0]["metadata"])

# Display the first 500 characters.
print("\nFirst page text:")
print(documents[0]["page_content"][:500])
