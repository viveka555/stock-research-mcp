"""MCP tools for stock research using Yahoo Finance."""

from datetime import datetime, timezone
from typing import Any

import pandas as pd
import yfinance as yf

from stock_research.server import mcp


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
# TOOL 1: GET STOCK INFORMATION
# ---------------------------------------------------------

@mcp.tool
def get_stock_info(symbol: str) -> dict[str, Any]:
    """
    Fetch basic company and market information.

    Examples: BEL.NS, TCS.NS, RELIANCE.NS
    """

    symbol = symbol.strip().upper()

    if not symbol:
        return {"symbol": symbol, "error": "Stock symbol cannot be empty."}

    try:
        stock = yf.Ticker(symbol)
        info = stock.info

        if not isinstance(info, dict) or not info:
            return {
                "symbol": symbol,
                "error": "Yahoo Finance returned no company information.",
            }

        company_information = build_stock_info(symbol, info)

        # No historical request is needed for this tool.
        price_information = build_price_information(info, pd.DataFrame())

        return {
            "symbol": symbol,
            "company_information": company_information,
            "price_information": price_information,
        }

    except Exception as error:
        return {
            "symbol": symbol,
            "error": f"Unable to retrieve stock information: {error}",
        }


# ---------------------------------------------------------
# TOOL 2: GET HISTORICAL STOCK DATA
# ---------------------------------------------------------

@mcp.tool
def get_historical_stock_data(
    symbol: str,
    period: str = "1mo",
    interval: str = "1d",
) -> dict[str, Any]:
    """
    Fetch historical Open, High, Low, Close and Volume data.

    Example: symbol='BEL.NS', period='1mo', interval='1d'
    """

    symbol = symbol.strip().upper()

    if not symbol:
        return {"symbol": symbol, "error": "Stock symbol cannot be empty."}

    try:
        stock = yf.Ticker(symbol)
        history = stock.history(period=period, interval=interval)

        if history.empty:
            return {
                "symbol": symbol,
                "error": (
                    "No historical data was returned. Check the symbol, "
                    "period and interval."
                ),
            }

        history = history.reset_index()
        records = []

        for row in history.to_dict(orient="records"):
            clean_row = {
                key: clean_value(value)
                for key, value in row.items()
            }
            records.append(clean_row)

        return {
            "symbol": symbol,
            "period": period,
            "interval": interval,
            "total_records": len(records),
            "historical_data": records,
        }

    except Exception as error:
        return {
            "symbol": symbol,
            "error": f"Unable to retrieve historical data: {error}",
        }


# ---------------------------------------------------------
# TOOL 3: GET COMPANY FINANCIALS
# ---------------------------------------------------------

@mcp.tool
def get_stock_financials(symbol: str) -> dict[str, Any]:
    """Fetch the income statement, balance sheet and cash flow statement."""

    symbol = symbol.strip().upper()

    if not symbol:
        return {"symbol": symbol, "error": "Stock symbol cannot be empty."}

    try:
        stock = yf.Ticker(symbol)

        financial_statements = {
            "income_statement": stock.income_stmt,
            "balance_sheet": stock.balance_sheet,
            "cash_flow": stock.cashflow,
        }

        result = {}

        for statement_name, dataframe in financial_statements.items():
            statement_records = []

            if dataframe is not None and not dataframe.empty:
                for metric, row in dataframe.iterrows():
                    metric_data = {"metric": str(metric)}

                    for date, value in row.items():
                        date_label = pd.Timestamp(date).date().isoformat()
                        metric_data[date_label] = clean_value(value)

                    statement_records.append(metric_data)

            result[statement_name] = statement_records

        return {
            "symbol": symbol,
            "financials": result,
        }

    except Exception as error:
        return {
            "symbol": symbol,
            "error": f"Unable to retrieve financial statements: {error}",
        }


# ---------------------------------------------------------
# TOOL 4: GET STOCK NEWS
# ---------------------------------------------------------

@mcp.tool
def get_stock_news(symbol: str) -> dict[str, Any]:
    """Fetch up to 10 recent news items associated with a stock."""

    symbol = symbol.strip().upper()

    if not symbol:
        return {"symbol": symbol, "error": "Stock symbol cannot be empty."}

    try:
        stock = yf.Ticker(symbol)
        news_items = stock.news or []

        formatted_news = []

        for item in news_items[:10]:
            if not isinstance(item, dict):
                continue

            content = item.get("content", item)

            if not isinstance(content, dict):
                continue

            provider = content.get("provider")
            if isinstance(provider, dict):
                publisher = provider.get("displayName")
            else:
                publisher = content.get("publisher") or provider

            canonical_url = content.get("canonicalUrl")
            if isinstance(canonical_url, dict):
                link = canonical_url.get("url")
            else:
                link = content.get("link") or canonical_url

            formatted_news.append(
                {
                    "title": content.get("title"),
                    "publisher": publisher,
                    "link": link,
                    "published": (
                        content.get("pubDate")
                        or content.get("providerPublishTime")
                    ),
                }
            )

        return {
            "symbol": symbol,
            "total_news": len(formatted_news),
            "news": formatted_news,
        }

    except Exception as error:
        return {
            "symbol": symbol,
            "error": f"Unable to retrieve stock news: {error}",
        }


# ---------------------------------------------------------
# TOOL 5: CALCULATE TECHNICAL INDICATORS
# ---------------------------------------------------------

@mcp.tool
def calculate_technical_indicators(
    symbol: str,
    period: str = "6mo",
) -> dict[str, Any]:
    """Calculate SMA, EMA, RSI and MACD from daily historical prices."""

    symbol = symbol.strip().upper()

    if not symbol:
        return {"symbol": symbol, "error": "Stock symbol cannot be empty."}

    try:
        stock = yf.Ticker(symbol)
        data = stock.history(period=period, interval="1d")

        return build_technical_indicators(symbol, data)

    except Exception as error:
        return {
            "symbol": symbol,
            "error": f"Unable to calculate technical indicators: {error}",
        }


# ---------------------------------------------------------
# TOOL 6: COMBINED STOCK ANALYSIS
# ---------------------------------------------------------

@mcp.tool
def get_stock_analysis(symbol: str) -> dict[str, Any]:
    """
    Return company information, technical indicators and price information.

    Historical prices are fetched once and reused for both the latest
    historical close and the technical indicators.
    """

    symbol = symbol.strip().upper()

    if not symbol:
        return {"symbol": symbol, "error": "Stock symbol cannot be empty."}

    try:
        # Create one ticker object for this analysis request.
        stock = yf.Ticker(symbol)

        # FETCH 1: Historical prices.
        historical_data = stock.history(
            period="6mo",
            interval="1d",
        )

        if historical_data.empty:
            return {
                "symbol": symbol,
                "error": (
                    f"No historical price data was returned for '{symbol}'. "
                    "Check the ticker symbol and exchange suffix."
                ),
            }

        # FETCH 2: Company information.
        # Initialize the variable BEFORE the try block. This guarantees
        # it always exists, even if Yahoo's company-info request fails.
        stock_information: dict[str, Any] = {}
        company_information_error = None

        try:
            fetched_information = stock.info

            if isinstance(fetched_information, dict):
                stock_information = fetched_information

            if not stock_information:
                company_information_error = (
                    "Yahoo Finance returned no company information."
                )

        except Exception as info_error:
            # Keep going: historical prices may still support technical data.
            company_information_error = (
                f"Company information could not be retrieved: {info_error}"
            )

        # PROCESS 1: Format company information.
        if stock_information:
            company_data = build_stock_info(symbol, stock_information)
        else:
            company_data = {
                "symbol": symbol,
                "error": company_information_error,
            }

        # PROCESS 2: Calculate indicators using the SAME historical data.
        technical_data = build_technical_indicators(
            symbol,
            historical_data,
        )

        if "error" in technical_data:
            return {
                "symbol": symbol,
                "error": technical_data["error"],
            }

        # PROCESS 3: Build standardized price fields.
        # stock_information has already been initialized and populated above.
        price_information = build_price_information(
            stock_information,
            historical_data,
        )

        # Timestamp indicates when this server assembled the response.
        retrieved_at = datetime.now(timezone.utc).isoformat()

        response = {
            "symbol": symbol,
            "company_information": company_data,
            "price_information": price_information,
            "technical_indicators": technical_data,
            "retrieved_at_utc": retrieved_at,
        }

        # Make partial data retrieval explicit instead of discarding
        # valid historical prices and indicators.
        if company_information_error:
            response["warnings"] = [company_information_error]

        return response

    except Exception as error:
        return {
            "symbol": symbol,
            "error": f"Unable to complete stock analysis: {error}",
        }
