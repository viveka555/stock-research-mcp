
from pathlib import Path

import pdfplumber


pdf_path = Path(
    "data/raw/BHEL/Annual_Report2025-26.pdf"
)

target_pages = [296, 326, 330, 331, 332, 333]

with pdfplumber.open(pdf_path) as pdf:

    for page_number in target_pages:

        page = pdf.pages[page_number - 1]
        text = page.extract_text()

        print("\n" + "=" * 70)
        print("PHYSICAL PAGE:", page_number)
        print("=" * 70)

        if not text:
            print("No text found.")
            continue

        lines = text.split("\n")

        for line_number, line in enumerate(lines[:20], start=1):
            print(f"{line_number:02d}. {line}")
