
from pathlib import Path
from typing import Any

from pypdf import PdfReader


def load_pdf_document(
    pdf_path: str,
    company: str,
    document_type: str,
    fiscal_year: str,
) -> list[dict[str, Any]]:
    """
    Extract text from a PDF, one page at a time.

    Each page is returned as a separate document with metadata.

    Args:
        pdf_path: Path to the PDF file.
        company: Company name or ticker, e.g. BEL.
        document_type: Type of document, e.g. annual_report.
        fiscal_year: Financial year, e.g. FY2025.

    Returns:
        A list containing page text and metadata.
    """

    # Convert the supplied path into a Path object.
    file_path = Path(pdf_path)

    # Check whether the PDF exists.
    if not file_path.exists():
        raise FileNotFoundError(
            f"PDF file not found: {file_path}"
        )

    # Open the PDF.
    pdf_reader = PdfReader(str(file_path))

    # Store the extracted pages here.
    documents = []

    # Process each page separately.
    for page_number, page in enumerate(pdf_reader.pages, start=1):

        # Extract text from the current page.
        page_text = page.extract_text()

        # Skip pages that contain no extractable text.
        if not page_text or not page_text.strip():
            continue

        # Store page content and its metadata.
        document = {
            "page_content": page_text.strip(),
            "metadata": {
                "source": file_path.name,
                "file_path": str(file_path),
                "company": company,
                "document_type": document_type,
                "fiscal_year": fiscal_year,
                "page": page_number,
            },
        }

        documents.append(document)

    # Raise an error if no text was extracted.
    if not documents:
        raise ValueError(
            f"No extractable text found in PDF: {file_path}"
        )

    return documents
