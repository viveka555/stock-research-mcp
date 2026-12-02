
from pathlib import Path

from pypdf import PdfReader


# --------------------------------------------------
# STEP 1: Define the annual report PDF path
# --------------------------------------------------

pdf_path = Path(
    "data/raw/BHEL/Annual_Report2025-26.pdf"
)


# --------------------------------------------------
# STEP 2: Load the PDF
# --------------------------------------------------

pdf_reader = PdfReader(str(pdf_path))

print("Total PDF pages:", len(pdf_reader.pages))


# --------------------------------------------------
# STEP 3: Define financial statement keywords
# --------------------------------------------------

financial_keywords = [
    "statement of profit and loss",
    "balance sheet",
    "cash flow statement",
    "revenue from operations",
    "segment revenue",
    "notes to accounts",
]


# --------------------------------------------------
# STEP 4: Search each PDF page
# --------------------------------------------------

for page_number, page in enumerate(
    pdf_reader.pages,
    start=1,
):

    page_text = page.extract_text()

    if not page_text:
        continue

    page_text_lower = page_text.lower()

    matched_keywords = []

    for keyword in financial_keywords:

        if keyword in page_text_lower:
            matched_keywords.append(keyword)

    # --------------------------------------------------
    # STEP 5: Display matching pages
    # --------------------------------------------------

    if matched_keywords:

        print("\n" + "=" * 70)
        print("PDF PAGE:", page_number)
        print("MATCHED KEYWORDS:", matched_keywords)
        print("=" * 70)

        print(page_text[:2000])
