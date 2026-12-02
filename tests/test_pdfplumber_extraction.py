
from pathlib import Path

import pdfplumber


# --------------------------------------------------
# STEP 1: PDF location
# --------------------------------------------------

pdf_path = Path(
    "data/raw/BHEL/Annual_Report2025-26.pdf"
)


# --------------------------------------------------
# STEP 2: Select pages to investigate
# --------------------------------------------------

# These are zero-based page indexes.
# They correspond to PDF pages 296, 326 and 335.

selected_pages = [295, 325, 334]


# --------------------------------------------------
# STEP 3: Open the PDF
# --------------------------------------------------

with pdfplumber.open(pdf_path) as pdf:

    for page_index in selected_pages:

        page = pdf.pages[page_index]

        print("\n" + "=" * 70)
        print("PDF PAGE:", page_index + 1)
        print("=" * 70)

        # Extract ordinary text.
        extracted_text = page.extract_text()

        print("\nEXTRACTED TEXT:")
        print(extracted_text[:2000] if extracted_text else "No text found")

        # Extract tables.
        extracted_tables = page.extract_tables()

        print("\nNUMBER OF TABLES:", len(extracted_tables))

        # Display each extracted table.
        for table_index, table in enumerate(
            extracted_tables,
            start=1,
        ):

            print(f"\nTABLE {table_index}")

            for row in table[:15]:
                print(row)
