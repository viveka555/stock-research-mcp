"""MCP tools for stock research using Yahoo Finance."""

from datetime import datetime, timezone
from typing import Any

import pandas as pd
import yfinance as yf

from stock_research.mcp_instance import mcp




# ---------------------------------------------------------
# HELPER 1: CONVERT PANDAS / NUMPY VALUES TO JSON VALUES
# ---------------------------------------------------------

def clean_value(value: Any) -> Any:
    """Convert pandas and NumPy scalar values into JSON-friendly values."""

    if isinstance(value, pd.Timestamp):
        return value.isoformat()

    # pd.isna() returns a Boolean for scalar values.
    if pd.isna(value):
        return None

    # Convert NumPy scalar values (for example, np.float64) to Python values.
    if hasattr(value, "item"):
        return value.item()

    return value


# ---------------------------------------------------------
# HELPER 2: BUILD COMPANY INFORMATION
# ---------------------------------------------------------

def build_stock_info(symbol: str, info: dict[str, Any]) -> dict[str, Any]:
    """Return a consistent set of company information fields."""

    return {
        "company_name": info.get("longName") or info.get("shortName"),
        "symbol": info.get("symbol") or symbol,
        "current_price": clean_value(
            info.get("currentPrice")
            if info.get("currentPrice") is not None
            else info.get("regularMarketPrice")
        ),
        "previous_close": clean_value(
            info.get("previousClose")
            if info.get("previousClose") is not None
            else info.get("regularMarketPreviousClose")
        ),
        "market_cap": clean_value(info.get("marketCap")),
        "sector": info.get("sector"),
        "industry": info.get("industry"),
        "currency": info.get("currency"),
    }


# ---------------------------------------------------------
# HELPER 3: BUILD STANDARDIZED PRICE INFORMATION
# ---------------------------------------------------------

def build_price_information(
    info: dict[str, Any],
    historical_data: pd.DataFrame,
) -> dict[str, Any]:
    """Combine Yahoo's reported prices with the latest historical close."""

    current_price = (
        info.get("currentPrice")
        if info.get("currentPrice") is not None
        else info.get("regularMarketPrice")
    )

    previous_close = (
        info.get("previousClose")
        if info.get("previousClose") is not None
        else info.get("regularMarketPreviousClose")
    )

    historical_close = None
    latest_market_date = None

    if not historical_data.empty and "Close" in historical_data.columns:
        historical_close = clean_value(historical_data["Close"].iloc[-1])

        # yfinance normally returns a DatetimeIndex for daily history.
        latest_index_value = pd.Timestamp(historical_data.index[-1])
        latest_market_date = latest_index_value.date().isoformat()

    return {
        "reported_current_price": clean_value(current_price),
        "previous_close": clean_value(previous_close),
        "latest_historical_close": historical_close,
        "latest_historical_date": latest_market_date,
        "currency": info.get("currency"),
        "price_sources": {
            "reported_current_price": "Yahoo Finance company information",
            "previous_close": "Yahoo Finance company information",
            "latest_historical_close": "Yahoo Finance historical daily data",
        },
    }


# ---------------------------------------------------------
# HELPER 4: CALCULATE TECHNICAL INDICATORS
# ---------------------------------------------------------

def build_technical_indicators(
    symbol: str,
    data: pd.DataFrame,
) -> dict[str, Any]:
    """Calculate SMA, EMA, RSI and MACD from historical closing prices."""

    if data.empty:
        return {"error": "No historical price data is available."}

    if "Close" not in data.columns:
        return {"error": "Closing price data is unavailable."}

    # Work on a copy so that the original historical DataFrame is unchanged.
    data = data.copy()

    close = data["Close"].astype(float)

    # Simple Moving Averages.
    data["SMA_20"] = close.rolling(window=20).mean()
    data["SMA_50"] = close.rolling(window=50).mean()

    # Exponential Moving Average.
    data["EMA_20"] = close.ewm(span=20, adjust=False).mean()

    # RSI (14-period simple-average gain/loss method).
    price_change = close.diff()
    gains = price_change.clip(lower=0)
    losses = -price_change.clip(upper=0)

    average_gain = gains.rolling(window=14).mean()
    average_loss = losses.rolling(window=14).mean()

    relative_strength = average_gain / average_loss
    data["RSI_14"] = 100 - (100 / (1 + relative_strength))

    # If average loss is zero and average gain is positive, RSI is 100.
    data.loc[
        (average_loss == 0) & (average_gain > 0),
        "RSI_14",
    ] = 100

    # MACD (12-period EMA minus 26-period EMA).
    ema_12 = close.ewm(span=12, adjust=False).mean()
    ema_26 = close.ewm(span=26, adjust=False).mean()

    data["MACD"] = ema_12 - ema_26
    data["MACD_signal"] = data["MACD"].ewm(
        span=9,
        adjust=False,
    ).mean()
    data["MACD_histogram"] = data["MACD"] - data["MACD_signal"]

    latest = data.iloc[-1]

    return {
        "symbol": symbol,
        "latest_price": clean_value(latest["Close"]),
        "SMA_20": clean_value(latest["SMA_20"]),
        "SMA_50": clean_value(latest["SMA_50"]),
        "EMA_20": clean_value(latest["EMA_20"]),
        "RSI_14": clean_value(latest["RSI_14"]),
        "MACD": clean_value(latest["MACD"]),
        "MACD_signal": clean_value(latest["MACD_signal"]),
        "MACD_histogram": clean_value(latest["MACD_histogram"]),
    }



# ---------------------------------------------------------
# HELPER 5: BUILD STANDARD ERROR RESPONSES
# ---------------------------------------------------------

def build_error_response(
    symbol: str,
    error_code: str,
    message: str,
    retryable: bool = False,
) -> dict[str, Any]:
    """
    Build a consistent error response for MCP tools.

    Args:
        symbol: Stock ticker requested by the user.
        error_code: Machine-readable error category.
        message: Human-readable explanation.
        retryable: Whether retrying the request may succeed.

    Returns:
        A dictionary containing standardized error details.
    """

    return {
        "symbol": symbol,
        "status": "error",
        "error": {
            "code": error_code,
            "message": message,
            "retryable": retryable,
        },
    }


# ---------------------------------------------------------
# TOOL 1: GET STOCK INFORMATION
# ---------------------------------------------------------

@mcp.tool
def get_stock_info(symbol: str) -> dict[str, Any]:
    """
    Fetch basic company and market information.

    Examples: BEL.NS, TCS.NS, RELIANCE.NS
    """

    # Normalize the ticker symbol.
    symbol = symbol.strip().upper()

    # Validate the input.
    if not symbol:
        return build_error_response(
            symbol=symbol,
            error_code="INVALID_INPUT",
            message="Stock symbol cannot be empty.",
            retryable=False,
        )

    try:
        # Create Yahoo Finance ticker.
        stock = yf.Ticker(symbol)

        # Fetch company information.
        info = stock.info

        # Check whether Yahoo returned valid information.
        if not isinstance(info, dict) or not info:
            return build_error_response(
                symbol=symbol,
                error_code="DATA_UNAVAILABLE",
                message="Yahoo Finance returned no company information.",
                retryable=False,
            )

        # Format company information.
        company_information = build_stock_info(symbol, info)

        # Format available market price information.
        price_information = build_price_information(
            info,
            pd.DataFrame(),
        )

        # Return successful response.
        return {
            "symbol": symbol,
            "status": "success",
            "company_information": company_information,
            "price_information": price_information,
        }

    except Exception as error:

        # Handle unexpected Yahoo Finance or network errors.
        return build_error_response(
            symbol=symbol,
            error_code="DATA_FETCH_FAILED",
            message=f"Unable to retrieve stock information: {error}",
            retryable=True,
        )



# ---------------------------------------------------------
# TOOL 2: GET HISTORICAL STOCK DATA
# ---------------------------------------------------------


@mcp.tool
def get_historical_stock_data(
    symbol: str,
    period: str = "1y",
    interval: str = "1d",
) -> dict[str, Any]:
    """
    Fetch historical stock market data.

    Examples:
        BEL.NS, TCS.NS, RELIANCE.NS
    """

    # Normalize the stock symbol.
    symbol = symbol.strip().upper()

    # Validate the symbol.
    if not symbol:
        return build_error_response(
            symbol=symbol,
            error_code="INVALID_INPUT",
            message="Stock symbol cannot be empty.",
            retryable=False,
        )

    try:
        # Create Yahoo Finance ticker.
        stock = yf.Ticker(symbol)

        # Fetch historical market data.
        history = stock.history(
            period=period,
            interval=interval,
        )

        # Handle empty historical data.
        if history.empty:
            return build_error_response(
                symbol=symbol,
                error_code="DATA_UNAVAILABLE",
                message="No historical stock data is available.",
                retryable=False,
            )

        # Convert the DataFrame index into a regular column.
        history = history.reset_index()

        # Convert historical records into JSON-friendly dictionaries.
        historical_data = []

        for record in history.to_dict(orient="records"):
            cleaned_record = {}

            for key, value in record.items():
                cleaned_record[key] = clean_value(value)

            historical_data.append(cleaned_record)

        # Return successful response.
        return {
            "symbol": symbol,
            "status": "success",
            "period": period,
            "interval": interval,
            "total_records": len(historical_data),
            "historical_data": historical_data,
        }

    except Exception as error:
        # Handle Yahoo Finance or network errors.
        return build_error_response(
            symbol=symbol,
            error_code="DATA_FETCH_FAILED",
            message=f"Unable to retrieve historical data: {error}",
            retryable=True,
        )



# ---------------------------------------------------------
# TOOL 3: GET COMPANY FINANCIALS
# ---------------------------------------------------------


@mcp.tool
def get_stock_financials(symbol: str) -> dict[str, Any]:
    """
    Fetch income statement, balance sheet, and cash flow data.
    """

    # Normalize the stock symbol.
    symbol = symbol.strip().upper()

    # Validate the symbol.
    if not symbol:
        return build_error_response(
            symbol=symbol,
            error_code="INVALID_INPUT",
            message="Stock symbol cannot be empty.",
            retryable=False,
        )

    try:
        # Create Yahoo Finance ticker.
        stock = yf.Ticker(symbol)

        # Fetch the three financial statements.
        income_statement = stock.income_stmt
        balance_sheet = stock.balance_sheet
        cash_flow = stock.cashflow

        # Store all statements in one dictionary.
        financial_statements = {
            "income_statement": income_statement,
            "balance_sheet": balance_sheet,
            "cash_flow": cash_flow,
        }

        formatted_financials = {}

        # Process each financial statement.
        for statement_name, statement_data in financial_statements.items():

            # Handle unavailable statements.
            if statement_data is None or statement_data.empty:
                formatted_financials[statement_name] = []
                continue

            statement_records = []

            # Convert each metric into a dictionary.
            for metric_name, row in statement_data.iterrows():

                metric_record = {
                    "metric": metric_name,
                    "values": {},
                }

                # Store values for each reporting date.
                for date, value in row.items():
                    metric_record["values"][str(date)] = clean_value(value)

                statement_records.append(metric_record)

            formatted_financials[statement_name] = statement_records

        # Check whether all three statements are unavailable.
        if not any(formatted_financials.values()):
            return build_error_response(
                symbol=symbol,
                error_code="DATA_UNAVAILABLE",
                message="No financial statements are available.",
                retryable=False,
            )

        # Return successful response.
        return {
            "symbol": symbol,
            "status": "success",
            "financials": formatted_financials,
        }

    except Exception as error:
        return build_error_response(
            symbol=symbol,
            error_code="DATA_FETCH_FAILED",
            message=f"Unable to retrieve financial statements: {error}",
            retryable=True,
        )



# ---------------------------------------------------------
# TOOL 4: GET STOCK NEWS
# ---------------------------------------------------------


@mcp.tool
def get_stock_news(symbol: str) -> dict[str, Any]:
    """
    Fetch recent news articles for a stock.
    """

    # Normalize the stock symbol.
    symbol = symbol.strip().upper()

    # Validate the symbol.
    if not symbol:
        return build_error_response(
            symbol=symbol,
            error_code="INVALID_INPUT",
            message="Stock symbol cannot be empty.",
            retryable=False,
        )

    try:
        # Create Yahoo Finance ticker.
        stock = yf.Ticker(symbol)

        # Fetch news articles.
        news_items = stock.news or []

        # Handle unavailable news.
        if not news_items:
            return build_error_response(
                symbol=symbol,
                error_code="DATA_UNAVAILABLE",
                message="No stock news is currently available.",
                retryable=False,
            )

        formatted_news = []

        # Process each news article.
        for item in news_items:

            # Some Yahoo Finance responses contain a nested content object.
            content = item.get("content", item)

            # Extract publisher information.
            provider = content.get("provider", {})

            # Extract article URL.
            canonical_url = content.get("canonicalUrl", {})
            article_url = canonical_url.get("url")

            # Fall back to the older link field if necessary.
            if not article_url:
                article_url = content.get("link")

            # Build a clean article record.
            formatted_news.append({
                "title": content.get("title"),
                "publisher": provider.get("displayName"),
                "published": content.get("pubDate")
                or content.get("displayTime"),
                "link": article_url,
            })

        # Return successful response.
        return {
            "symbol": symbol,
            "status": "success",
            "total_news": len(formatted_news),
            "news": formatted_news,
        }

    except Exception as error:
        return build_error_response(
            symbol=symbol,
            error_code="DATA_FETCH_FAILED",
            message=f"Unable to retrieve stock news: {error}",
            retryable=True,
        )


# ---------------------------------------------------------
# TOOL 5: CALCULATE TECHNICAL INDICATORS
# ---------------------------------------------------------


@mcp.tool
def calculate_technical_indicators(
    symbol: str,
    period: str = "6mo",
) -> dict[str, Any]:
    """
    Calculate SMA, EMA, RSI and MACD for a stock.
    """

    # Normalize the stock symbol.
    symbol = symbol.strip().upper()

    # Validate the symbol.
    if not symbol:
        return build_error_response(
            symbol=symbol,
            error_code="INVALID_INPUT",
            message="Stock symbol cannot be empty.",
            retryable=False,
        )

    try:
        # Create Yahoo Finance ticker.
        stock = yf.Ticker(symbol)

        # Fetch historical daily price data.
        data = stock.history(
            period=period,
            interval="1d",
        )

        # Handle unavailable historical data.
        if data.empty:
            return build_error_response(
                symbol=symbol,
                error_code="DATA_UNAVAILABLE",
                message="No historical price data is available.",
                retryable=False,
            )

        # Reuse the existing indicator calculation helper.
        result = build_technical_indicators(symbol, data)

        # Handle calculation errors from the helper.
        if "error" in result:
            return build_error_response(
                symbol=symbol,
                error_code="DATA_UNAVAILABLE",
                message=result["error"],
                retryable=False,
            )

        # Return calculated indicators.
        return {
            **result,
            "status": "success",
        }

    except Exception as error:
        return build_error_response(
            symbol=symbol,
            error_code="DATA_FETCH_FAILED",
            message=f"Unable to calculate technical indicators: {error}",
            retryable=True,
        )

# ---------------------------------------------------------
# TOOL 6: COMBINED STOCK ANALYSIS
# ---------------------------------------------------------


@mcp.tool
def get_stock_analysis(symbol: str) -> dict[str, Any]:
    """
    Fetch combined company information, price information,
    and technical indicators using shared historical data.
    """

    # Normalize the stock symbol.
    symbol = symbol.strip().upper()

    # Validate the symbol.
    if not symbol:
        return build_error_response(
            symbol=symbol,
            error_code="INVALID_INPUT",
            message="Stock symbol cannot be empty.",
            retryable=False,
        )

    try:
        # Create one Yahoo Finance ticker object.
        stock = yf.Ticker(symbol)

        # -----------------------------------------
        # STEP 1: FETCH HISTORICAL PRICE DATA
        # -----------------------------------------

        historical_data = stock.history(
            period="6mo",
            interval="1d",
        )

        # Historical data is essential for this analysis.
        if historical_data.empty:
            return build_error_response(
                symbol=symbol,
                error_code="DATA_UNAVAILABLE",
                message="No historical price data is available.",
                retryable=False,
            )

        # -----------------------------------------
        # STEP 2: FETCH COMPANY INFORMATION
        # -----------------------------------------

        warnings = []
        stock_information = {}

        try:
            stock_information = stock.info

            if not isinstance(stock_information, dict):
                stock_information = {}

            if not stock_information:
                warnings.append(
                    "Company information is unavailable."
                )

        except Exception as error:
            warnings.append(
                f"Company information could not be retrieved: {error}"
            )

        # -----------------------------------------
        # STEP 3: BUILD COMPANY INFORMATION
        # -----------------------------------------

        company_information = build_stock_info(
            symbol,
            stock_information,
        )

        # -----------------------------------------
        # STEP 4: BUILD PRICE INFORMATION
        # -----------------------------------------

        price_information = build_price_information(
            stock_information,
            historical_data,
        )

        # -----------------------------------------
        # STEP 5: CALCULATE TECHNICAL INDICATORS
        # -----------------------------------------

        technical_indicators = build_technical_indicators(
            symbol,
            historical_data,
        )

        # Handle indicator calculation errors.
        if "error" in technical_indicators:
            return build_error_response(
                symbol=symbol,
                error_code="CALCULATION_FAILED",
                message=technical_indicators["error"],
                retryable=False,
            )

        # -----------------------------------------
        # STEP 6: BUILD FINAL RESPONSE
        # -----------------------------------------

        return {
            "symbol": symbol,
            "status": "success",
            "company_information": company_information,
            "price_information": price_information,
            "technical_indicators": technical_indicators,
            "retrieved_at_utc": datetime.now(
                timezone.utc
            ).isoformat(),
            "warnings": warnings,
        }

    except Exception as error:
        return build_error_response(
            symbol=symbol,
            error_code="DATA_FETCH_FAILED",
            message=f"Unable to perform stock analysis: {error}",
            retryable=True,
        )


# ---------------------------------------------------------
# TOOL 7: SEARCH FINANCIAL RECORDS USING FINANCIAL RAG
# ---------------------------------------------------------

@mcp.tool
def search_financial_records(
    query: str,
    top_k: int = 5,
    company: str | None = None,
    fiscal_year: str | None = None,
    reporting_scope: str | None = None,
    metric: str | None = None,
) -> dict[str, Any]:
    """
    Search annual-report financial records using semantic retrieval.

    Examples:
        - What was BHEL's current ratio in FY 2025-26?
        - Show BHEL's Power Segment revenue.
        - What were BHEL's trade receivable days?

    Optional filters:
        company, fiscal_year, reporting_scope, metric
    """

    try:
        # Normalize optional filters.
        # Empty strings and placeholder values become None.
        optional_filters = {
            "company": company,
            "fiscal_year": fiscal_year,
            "reporting_scope": reporting_scope,
            "metric": metric,
        }

        for filter_name, filter_value in optional_filters.items():
            if isinstance(filter_value, str):
                cleaned_value = filter_value.strip()

                if cleaned_value.lower() in {
                    "", "leave empty", "null", "none"
                }:
                    optional_filters[filter_name] = None
                else:
                    optional_filters[filter_name] = cleaned_value

        # Update individual filter variables.
        company = optional_filters["company"]
        fiscal_year = optional_filters["fiscal_year"]
        reporting_scope = optional_filters["reporting_scope"]
        metric = optional_filters["metric"]

        # Load the financial retriever only when this tool is called.
        from stock_research.rag.financial_retriever import (
            retrieve_financial_records,
        )

        # Call the existing financial RAG retrieval pipeline.
        records = retrieve_financial_records(
            query=query,
            top_k=top_k,
            company=company,
            fiscal_year=fiscal_year,
            reporting_scope=reporting_scope,
            metric=metric,
        )

        # Return retrieved records with source metadata.
        return {
            "status": "success",
            "query": query,
            "filters": {
                "company": company,
                "fiscal_year": fiscal_year,
                "reporting_scope": reporting_scope,
                "metric": metric,
            },
            "total_records": len(records),
            "records": records,
        }

    except ValueError as error:
        return {
            "status": "error",
            "error": {
                "code": "INVALID_INPUT",
                "message": str(error),
                "retryable": False,
            },
        }

    except Exception as error:
        return {
            "status": "error",
            "error": {
                "code": "FINANCIAL_RETRIEVAL_FAILED",
                "message": str(error),
                "retryable": True,
            },
        }
