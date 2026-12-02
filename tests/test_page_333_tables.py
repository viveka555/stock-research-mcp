
from pathlib import Path

import pdfplumber


pdf_path = Path(
    "data/raw/BHEL/Annual_Report2025-26.pdf"
)

target_page = 333

with pdfplumber.open(pdf_path) as pdf:
    page = pdf.pages[target_page - 1]

    print("PHYSICAL PAGE:", target_page)

    tables = page.extract_tables()

    print("\nTOTAL TABLES:", len(tables))

    for table_index, table in enumerate(tables, start=1):
        print("\n" + "=" * 70)
        print("TABLE:", table_index)
        print("=" * 70)

        for row in table:
            print(row)
