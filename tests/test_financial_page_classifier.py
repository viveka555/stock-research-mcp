from pathlib import Path

import pdfplumber


# ---------------------------------------------------------
# STEP 1: PDF location
# ---------------------------------------------------------

pdf_path = Path(
    "data/raw/BHEL/Annual_Report2025-26.pdf"
)


# ---------------------------------------------------------
# STEP 2: Initialize classification tracking
# ---------------------------------------------------------

classification_counts = {}

# This variable remembers the current financial statement scope.
# It changes when a new SFS or CFS section begins.
current_reporting_scope = "not_identified"


# ---------------------------------------------------------
# STEP 3: Open PDF and inspect every page
# ---------------------------------------------------------

with pdfplumber.open(pdf_path) as pdf:

    print("Total PDF pages:", len(pdf.pages))

    for page_number, page in enumerate(pdf.pages, start=1):

        extracted_text = page.extract_text()

        # Default values for each page.
        page_category = "other"
        reporting_scope = "not_identified"
        extraction_quality = "good"

        # -------------------------------------------------
        # STEP 4: Handle empty pages
        # -------------------------------------------------

        if not extracted_text or not extracted_text.strip():

            page_category = "empty_page"
            extraction_quality = "empty"

        else:

            # Split extracted text into individual lines.
            lines = [
                line.strip()
                for line in extracted_text.split("\n")
                if line.strip()
            ]

            # Use the first 15 lines for heading detection.
            first_lines = [
                line.lower()
                for line in lines[:15]
            ]

            first_line = first_lines[0]

            first_text = " ".join(first_lines)

            # -------------------------------------------------
            # STEP 5: Detect extraction quality
            # -------------------------------------------------

            replacement_char_count = extracted_text.count("\ufffd")

            private_use_char_count = sum(
                1
                for character in extracted_text
                if (
                    0xE000 <= ord(character) <= 0xF8FF
                    or 0xF0000 <= ord(character) <= 0xFFFFD
                    or 0x100000 <= ord(character) <= 0x10FFFD
                )
            )

            if (
                replacement_char_count > 5
                or private_use_char_count > 10
            ):
                extraction_quality = "poor"

            # -------------------------------------------------
            # STEP 6: Manage reporting scope
            # -------------------------------------------------

            # These headings indicate that the previous financial
            # statement section has ended.
            section_boundary_keywords = [
                "additional information",
                "notice",
                "board report",
                "board's report",
            ]

            if any(
                first_line.startswith(keyword)
                for keyword in section_boundary_keywords
            ):
                current_reporting_scope = "not_identified"

            # Detect an explicit financial statement marker.
            if first_line == "financial statements (cfs)":
                current_reporting_scope = "consolidated"

            elif first_line == "financial statements (sfs)":
                current_reporting_scope = "standalone"

            # Use the current scope for this page.
            reporting_scope = current_reporting_scope

            # -------------------------------------------------
            # STEP 7: Classify the page
            # -------------------------------------------------

            # A. Empty or corrupted extraction
            if extraction_quality == "poor":

                page_category = "low_quality_text"

            # B. Infographic
            elif "value creation model" in first_text:

                page_category = "infographic"

            # C. Index or contents page
            elif (
                "board's report" in first_text
                and "annexure" in first_text
                and "management discussion and analysis" in first_text
            ):

                page_category = "index_page"

            # D. Shareholding table
            elif (
                "distribution of shareholding" in first_text
                or "shareholding pattern" in first_text
            ):

                page_category = "shareholding_table"

            # E. Segment table
            elif (
                "consolidated operating segments" in first_text
                or "segment revenue from operations" in first_text
            ):

                page_category = "segment_table"

            # F. Financial statement headings
            elif any(
                line.strip() in {
                    "balance sheet",
                    "statement of profit and loss",
                    "cash flow statement",
                    "statement of changes in equity",
                }
                for line in first_lines
            ):

                page_category = "financial_statement"

            # G. Financial note tables with an identified scope
            elif (
                reporting_scope != "not_identified"
                and any(
                    keyword in first_text
                    for keyword in [
                        "revenue from operations",
                        "other income",
                        "total assets",
                        "total liabilities",
                    ]
                )
            ):

                page_category = "financial_table"

            # H. Financial tables without an identified scope
            # Page 55 is an example.
            elif (
                "financial performance" in first_text
                and "particulars" in first_text
                and "for the year ended" in first_text
            ):

                page_category = "financial_table"

            # I. Governance-related documents
            elif any(
                keyword in first_text
                for keyword in [
                    "ceo and cfo certificate",
                    "company secretaries",
                    "corporate governance",
                    "independent director",
                ]
            ):

                page_category = "governance_document"

            # J. Narrative content
            elif any(
                keyword in first_text
                for keyword in [
                    "management discussion",
                    "financial performance",
                    "operational performance",
                    "business overview",
                ]
            ):

                page_category = "narrative"

        # -------------------------------------------------
        # STEP 8: Count classifications
        # -------------------------------------------------

        classification_counts[page_category] = (
            classification_counts.get(page_category, 0) + 1
        )

        # -------------------------------------------------
        # STEP 9: Print important classifications
        # -------------------------------------------------

        if page_category != "other":

            print("\n" + "=" * 65)
            print("PDF PAGE:", page_number)
            print("CATEGORY:", page_category)
            print("REPORTING SCOPE:", reporting_scope)
            print("EXTRACTION QUALITY:", extraction_quality)

            if extracted_text and extracted_text.strip():
                print("FIRST LINE:", lines[0])

    # -----------------------------------------------------
    # STEP 10: Display classification summary
    # -----------------------------------------------------

    print("\n\nCLASSIFICATION SUMMARY")
    print("=" * 65)

    for category, count in sorted(
        classification_counts.items()
    ):
        print(f"{category:<25} {count}")