from pathlib import Path

import pdfplumber


# PDF location
pdf_path = Path(
    "data/raw/BHEL/Annual_Report2025-26.pdf"
)

# Physical PDF pages to inspect
target_pages = [235, 333, 334, 336]

with pdfplumber.open(pdf_path) as pdf:

    for page_number in target_pages:

        # pdfplumber uses zero-based indexing.
        page = pdf.pages[page_number - 1]

        extracted_text = page.extract_text()

        print("\n" + "=" * 70)
        print("PHYSICAL PDF PAGE:", page_number)
        print("=" * 70)

        if extracted_text:

            lines = extracted_text.split("\n")

            for line_number, line in enumerate(
                lines[:30],
                start=1
            ):
                print(f"{line_number:02d}. {line}")

        else:
            print("No extractable text found.")