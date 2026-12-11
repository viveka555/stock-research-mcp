# Institutional Stock Research MCP

An MCP-based stock research assistant that exposes market-data,
financial-analysis, technical-indicator, and financial-document
retrieval capabilities through an MCP-compatible client.

> **Project status:** Core MCP tools and a separate financial-record RAG
> pipeline have been implemented. The current retrieval evaluation is a
> small smoke test, not a production benchmark.

## Overview

This project uses FastMCP to expose stock-research capabilities as Model
Context Protocol (MCP) tools. It combines market-data retrieval and
technical analysis with a financial-document RAG pipeline for searching
structured records extracted from annual reports.

The financial RAG pipeline uses a dedicated ChromaDB collection,
separate from the narrative RAG collection.

## Capabilities

-   Retrieve stock and company information.
-   Retrieve historical stock data.
-   Retrieve available company financial information.
-   Retrieve stock-related news.
-   Calculate technical indicators.
-   Run the stock-analysis tool.
-   Search financial records extracted from annual reports.
-   Filter financial retrieval by company, fiscal year, reporting scope,
    and metric.
-   Evaluate retrieval using Hit Rate@K and Mean Reciprocal Rank (MRR).

## Architecture

### MCP server

``` text
MCP Client
    |
    v
FastMCP Server
    |
    v
Shared MCP instance
    |
    +-- get_stock_info
    +-- get_historical_stock_data
    +-- get_stock_financials
    +-- get_stock_news
    +-- calculate_technical_indicators
    +-- get_stock_analysis
    +-- search_financial_records
```

The shared FastMCP instance is defined in
`src/stock_research/mcp_instance.py`. The server imports the tools
module so its registrations are attached to that shared instance, then
starts the server.

### Financial RAG

``` text
Annual Report PDF
       |
       v
PDF extraction
       |
       v
Financial table normalization
       |
       v
Financial record validation
       |
       v
BGE embeddings
       |
       v
Dedicated ChromaDB collection
       |
       v
Financial retriever
       |
       v
search_financial_records MCP tool
```

## Technology Stack

  Area                             Technology
  -------------------------------- --------------------------
  Language                         Python
  MCP server                       FastMCP
  Protocol                         Model Context Protocol
  Market data                      yfinance
  Vector database                  ChromaDB
  Embedding model                  `BAAI/bge-small-en-v1.5`
  Testing                          pytest
  Environment and package runner   uv

## Repository Structure

The following paths are referenced by the current implementation.
Additional project files may exist.

``` text
stock-research-mcp/
|
+-- data/
|   +-- raw/
|   |   +-- BHEL/
|   |       +-- Annual_Report2025-26.pdf
|   +-- chroma_db/
|
+-- scripts/
|   +-- ingest_bhel_financial_records.py
|   +-- evaluate_financial_retrieval.py
|
+-- src/
|   +-- stock_research/
|       +-- mcp_instance.py
|       +-- server.py
|       +-- tools.py
|       +-- rag/
|           +-- embeddings.py
|           +-- financial_vector_store.py
|           +-- financial_retriever.py
|
+-- tests/
|   +-- test_financial_pipeline.py
|   +-- test_financial_schema.py
|   +-- test_financial_vector_store.py
|   +-- test_financial_retriever.py
|
+-- pyproject.toml
+-- README.md
```

## Prerequisites

-   Python version compatible with the project's dependency
    configuration. The development environment has used Python 3.13.15.
-   [uv](https://docs.astral.sh/uv/) installed.
-   Git.
-   Access to upstream data sources used by the market-data tools.
-   The annual-report PDF if rebuilding the BHEL financial collection.

## Setup

Clone the repository:

``` bash
git clone https://github.com/viveka555/stock-research-mcp.git
cd stock-research-mcp
```

Synchronize the environment using the repository's uv configuration:

``` bash
uv sync
```

Activate the environment in PowerShell:

``` powershell
.venv\Scripts\Activate.ps1
```

Alternatively, run commands through `uv run` without manually activating
the environment.

> **Configuration:** Check the project's configuration and tool
> implementations for required environment variables or API credentials.
> Never commit secrets, access tokens, or `.env` files.

## Run the MCP Server

From the repository root:

``` powershell
uv run python -m stock_research.server
```

The MCP client configuration depends on the client application. Follow
that client's MCP setup instructions and point it to the correct `uv`
executable and repository directory.

## Available MCP Tools

  -----------------------------------------------------------------------
  Tool                                Purpose
  ----------------------------------- -----------------------------------
  `get_stock_info`                    Retrieves stock/company
                                      information.

  `get_historical_stock_data`         Retrieves historical stock-market
                                      data.

  `get_stock_financials`              Retrieves available company
                                      financial information.

  `get_stock_news`                    Retrieves stock-related news.

  `calculate_technical_indicators`    Calculates technical indicators.

  `get_stock_analysis`                Provides a stock-analysis workflow.

  `search_financial_records`          Searches financial records
                                      extracted from annual reports.
  -----------------------------------------------------------------------

Refer to `src/stock_research/tools.py` and the corresponding
implementation modules for exact input parameters and output schemas.

## Financial RAG Pipeline

### Current source document

The current BHEL ingestion work uses:

``` text
data/raw/BHEL/Annual_Report2025-26.pdf
```

The PDF has 380 pages; 378 were identified as text-bearing pages during
the ingestion work. The targeted financial table extraction and
normalization workflow produced 14 validated financial records.

### Vector collection

Financial records are stored in the dedicated ChromaDB collection:

``` text
stock_research_financial_records
```

The narrative RAG collection is kept separate. Previously verified
counts were 14 financial records and 603 narrative records.

### Metadata filtering

The financial retriever supports filtering by:

-   Company
-   Fiscal year
-   Reporting scope
-   Metric

Metric matching is case-insensitive. A normalized metric value is stored
for filtering while the display metric retains its original form.

Do not assume a financial record is consolidated or standalone unless
the source supports that conclusion. Some reporting-scope values in the
current extraction remain unidentified.

### Ingest or update financial records

The ingestion script is:

``` powershell
uv run python scripts/ingest_bhel_financial_records.py
```

Run it when you intend to rebuild or update the financial records. The
ingestion workflow uses stable record identifiers so existing records
can be updated rather than duplicated.

## Financial Retrieval Evaluation

Run:

``` powershell
uv run python scripts/evaluate_financial_retrieval.py
```

The current script:

1.  Loads the existing financial ChromaDB collection.
2.  Executes five predefined financial questions.
3.  Retrieves the top five records using the configured embedding model.
4.  Checks whether the expected metric appears in the retrieved records.
5.  Calculates Hit Rate@5 and Mean Reciprocal Rank (MRR).
6.  Displays source evidence and retrieval distance.

The evaluation script reads from the existing collection and does not
insert, update, or delete records.

> **Evaluation caveat:** Five questions are suitable for a smoke test,
> not a reliable production benchmark. A stronger evaluation should use
> more representative questions, manually reviewed relevance labels,
> multiple fiscal years, and metrics such as Precision@K, Recall@K, and
> nDCG@K.

## Testing

Run the complete test suite:

``` powershell
uv run pytest -v
```

Run an individual test module:

``` powershell
uv run pytest tests/test_financial_retriever.py -v
```

Run the full suite after changes to ingestion, vector-store, retriever,
or MCP tool-registration code.

## MCP Inspector

MCP Inspector can be used to connect to the local server and inspect
registered tools.

A previously used Windows command is:

``` powershell
npx -y @modelcontextprotocol/inspector C:\Users\USER\.local\bin\uv.exe --directory C:\Users\USER\Desktop\stock-research-mcp run python -m stock_research.server
```

Replace the executable and repository paths with the paths on your
machine.

After connecting, verify that all seven tools are visible and test
representative inputs and outputs.

## Data and Storage

-   Source annual reports are stored under `data/raw/`.
-   ChromaDB persistence is stored under `data/chroma_db/`.
-   Financial and narrative collections are separate.
-   Avoid committing large source documents, generated vector-store
    files, local virtual environments, credentials, or machine-specific
    artifacts unless the repository explicitly intends to version them.
-   Preserve source evidence such as report name, page number, unit,
    fiscal year, and reporting scope wherever available.

## Current Limitations

-   The financial-record dataset currently contains a small number of
    normalized records from the targeted BHEL annual-report table.
-   The current retrieval evaluation contains only five predefined
    questions.
-   Metric-name substring matching is a basic smoke-test relevance
    check; it is not a complete relevance-judgment process.
-   Financial values and reporting scope must be interpreted using the
    source document. Do not infer missing units or reporting scope.
-   Market-data availability and returned fields depend on the upstream
    provider.
-   This project is a research tool, not investment advice. Verify
    source data and calculations independently before making financial
    decisions.

## Development Workflow

For each feature:

1.  Understand the existing implementation before changing it.

2.  Make a focused change.

3.  Run the relevant tests.

4.  Run the complete test suite.

5.  Inspect the working tree:

    ``` powershell
    git status
    git diff
    git diff --check
    ```

6.  Stage only files belonging to the feature.

7.  Review staged changes:

    ``` powershell
    git diff --cached
    git diff --cached --check
    ```

8.  Commit with a focused message.

9.  Push and verify the working tree:

    ``` powershell
    git push origin main
    git status
    ```

## License

No license has been specified here. Add a `LICENSE` file and update this
section before distributing the project under an open-source license.
