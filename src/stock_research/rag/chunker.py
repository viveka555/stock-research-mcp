
from typing import Any

from langchain_text_splitters import RecursiveCharacterTextSplitter


# Configure the text splitter.
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=2500,
    chunk_overlap=400,
    separators=[
        "\n\n",
        "\n",
        ". ",
        " ",
        "",
    ],
    add_start_index=True,
)


def create_document_chunks(
    documents: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Split extracted PDF pages into smaller text chunks.

    Each chunk retains the original PDF metadata.
    """

    all_chunks = []

    # Process each extracted PDF page.
    for document in documents:

        # Get the extracted text.
        page_text = document["page_content"]

        # Get the original page metadata.
        page_metadata = document["metadata"]

        # Split the page text into smaller chunks.
        split_texts = text_splitter.split_text(page_text)

        # Process each chunk.
        for chunk_index, chunk_text in enumerate(split_texts):

            # Copy original metadata.
            chunk_metadata = page_metadata.copy()

            # Store the chunk's position within the original PDF page.
            chunk_metadata["chunk_index"] = chunk_index

            # Store the chunk and metadata.
            chunk = {
                "page_content": chunk_text,
                "metadata": chunk_metadata,
            }

            all_chunks.append(chunk)

    return all_chunks

