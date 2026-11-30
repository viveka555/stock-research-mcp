
import yfinance as yf
import pandas as pd

from typing import Any
from stock_research.server import mcp


# ---------------------------------------------------------
# HELPER: Convert pandas values into JSON-friendly values
# ---------------------------------------------------------

def clean_value(value: Any) -> Any:
    """Convert pandas and NumPy values into JSON-friendly values."""

    if pd.isna(value):
        return None

    if hasattr(value, "item"):
        return value.item()

    if isinstance(value, pd.Timestamp):
        return value.isoformat()

    return value



def validate_stock_symbol(symbol: str) -> tuple[bool, str]:
    """
    Check whether Yahoo Finance can retrieve price data for a symbol.

    Returns:
        (True, message) when price data is available.
        (False, message) when the symbol cannot be validated.
    """

    # Remove accidental spaces and convert to uppercase.
    symbol = symbol.strip().upper()

    if not symbol:
        return False, "Stock symbol cannot be empty."

    try:
        stock = yf.Ticker(symbol)

        # Request a small amount of recent price data.
        history = stock.history(period="5d", interval="1d")

        # Empty history means Yahoo did not return price data.
        if history.empty:
            return False, (
                f"No price data found for '{symbol}'. "
                "Check the ticker symbol and exchange suffix. "
                "For Indian stocks, try a suffix such as .NS or .BO."
            )

        return True, "Stock symbol validated successfully."

    except Exception as error:
        return False, (
            f"Unable to validate '{symbol}' with Yahoo Finance: {error}"
        )


# ---------------------------------------------------------
# HELPER: BUILD COMPANY INFORMATION
# ---------------------------------------------------------

def build_stock_info(symbol: str, info: dict) -> dict:
    """
    Format Yahoo Finance company information into a clean dictionary.
    """

    return {
        "company_name": info.get("longName"),
        "symbol": info.get("symbol") or symbol,
        "current_price": (
            info.get("currentPrice")
            or info.get("regularMarketPrice")
        ),
        "previous_close": (
            info.get("previousClose")
            or info.get("regularMarketPreviousClose")
        ),
        "market_cap": info.get("marketCap"),
        "sector": info.get("sector"),
        "industry": info.get("industry"),
        "currency": info.get("currency")
    }


# ---------------------------------------------------------
# HELPER: CALCULATE TECHNICAL INDICATORS
# ---------------------------------------------------------

def build_technical_indicators(symbol: str, data: pd.DataFrame) -> dict:
    """
    Calculate technical indicators using an already-fetched
    historical price DataFrame.
    """

    if data.empty:
        return {"error": "No price data available."}

    if "Close" not in data.columns:
        return {"error": "Closing price data is unavailable."}

    # Extract closing prices.
    close = data["Close"]

    # Simple Moving Averages.
    data["SMA_20"] = close.rolling(window=20).mean()
    data["SMA_50"] = close.rolling(window=50).mean()

    # Exponential Moving Average.
    data["EMA_20"] = close.ewm(
        span=20,
        adjust=False
    ).mean()

    # RSI calculation.
    price_change = close.diff()

    gains = price_change.clip(lower=0)
    losses = -price_change.clip(upper=0)

    average_gain = gains.rolling(window=14).mean()
    average_loss = losses.rolling(window=14).mean()

    relative_strength = average_gain / average_loss

    data["RSI_14"] = 100 - (
        100 / (1 + relative_strength)
    )

    # MACD calculation.
    ema_12 = close.ewm(
        span=12,
        adjust=False
    ).mean()

    ema_26 = close.ewm(
        span=26,
        adjust=False
    ).mean()

    data["MACD"] = ema_12 - ema_26

    data["MACD_signal"] = data["MACD"].ewm(
        span=9,
        adjust=False
    ).mean()

    data["MACD_histogram"] = (
        data["MACD"] - data["MACD_signal"]
    )

    # Get the latest available trading record.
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
        "MACD_histogram": clean_value(
            latest["MACD_histogram"]
        )
    }


# ---------------------------------------------------------
# TOOL 1: GET STOCK INFORMATION
# ---------------------------------------------------------

@mcp.tool
def get_stock_info(symbol: str) -> dict:
    """
    Fetch basic company and stock information.
    Example: BEL.NS, TCS.NS, RELIANCE.NS
    """


    is_valid, message = validate_stock_symbol(symbol)

    if not is_valid:
        return {
            "symbol": symbol,
            "error": message
        }

    try:
        symbol = symbol.strip().upper()

        stock = yf.Ticker(symbol)

        # Fetch company information.
        info = stock.info

        if not info or not info.get("symbol"):
            return {
                "symbol": symbol,
                "error": "Company information is unavailable."
            }

        # Reuse the shared formatting helper.
        return build_stock_info(symbol, info)

    except Exception as error:
        return {
            "symbol": symbol,
            "error": str(error)
        }
    

# ---------------------------------------------------------
# TOOL 2: GET HISTORICAL STOCK DATA
# ---------------------------------------------------------

@mcp.tool
def get_historical_stock_data(
    symbol: str,
    period: str = "1mo",
    interval: str = "1d"
) -> dict:
    """
    Fetch historical Open, High, Low, Close and Volume data.

    Example:
    symbol = BEL.NS
    period = 1mo
    interval = 1d
    """
    symbol = symbol.strip().upper()
    
    is_valid, message = validate_stock_symbol(symbol)
    
    if not is_valid:
        return {
                "symbol": symbol,
                "error": message
        }
    
    try:
        stock = yf.Ticker(symbol)

        history = stock.history(
            period=period,
            interval=interval
        )

        if history.empty:
            return {"error": "No historical data found."}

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
            "historical_data": records
        }

    except Exception as error:
        return {"error": str(error)}


# ---------------------------------------------------------
# TOOL 3: GET COMPANY FINANCIALS
# ---------------------------------------------------------

@mcp.tool
def get_stock_financials(symbol: str) -> dict:
    """
    Fetch income statement, balance sheet and cash flow data.
    """
    symbol = symbol.strip().upper()

    is_valid, message = validate_stock_symbol(symbol)

    if not is_valid:
        return {
            "symbol": symbol,
            "error": message
        }
    
    try:
        stock = yf.Ticker(symbol)

        financial_statements = {
            "income_statement": stock.income_stmt,
            "balance_sheet": stock.balance_sheet,
            "cash_flow": stock.cashflow
        }

        result = {}

        for statement_name, dataframe in financial_statements.items():

            statement_records = []

            if dataframe is not None and not dataframe.empty:

                for metric, row in dataframe.iterrows():

                    metric_data = {
                        "metric": str(metric)
                    }

                    for date, value in row.items():
                        metric_data[str(date.date())] = clean_value(value)

                    statement_records.append(metric_data)

            result[statement_name] = statement_records

        return {
            "symbol": symbol,
            "financials": result
        }

    except Exception as error:
        return {"error": str(error)}


# ---------------------------------------------------------
# TOOL 4: GET STOCK NEWS
# ---------------------------------------------------------

@mcp.tool
def get_stock_news(symbol: str) -> dict:
    """
    Fetch the latest available news for a stock.
    """
    symbol = symbol.strip().upper()

    is_valid, message = validate_stock_symbol(symbol)

    if not is_valid:
        return {
            "symbol": symbol,
            "error": message
        }
    
    try:
        stock = yf.Ticker(symbol)
        news_items = stock.news

        formatted_news = []

        for item in news_items[:10]:

            content = item.get("content", item)

            formatted_news.append({
                "title": content.get("title"),
                "publisher": (
                    content.get("publisher")
                    or content.get("provider", {}).get("displayName")
                ),
                "link": (
                    content.get("link")
                    or content.get("canonicalUrl", {}).get("url")
                ),
                "published": (
                    content.get("pubDate")
                    or content.get("providerPublishTime")
                )
            })

        return {
            "symbol": symbol,
            "total_news": len(formatted_news),
            "news": formatted_news
        }

    except Exception as error:
        return {"error": str(error)}


# ---------------------------------------------------------
# TOOL 5: CALCULATE TECHNICAL INDICATORS
# ---------------------------------------------------------


@mcp.tool
def calculate_technical_indicators(
    symbol: str,
    period: str = "6mo"
) -> dict:
    """
    Calculate SMA, EMA, RSI and MACD.
    """


    is_valid, message = validate_stock_symbol(symbol)

    if not is_valid:
        return {
            "symbol": symbol,
            "error": message
        }

    try:
        symbol = symbol.strip().upper()

        stock = yf.Ticker(symbol)

        # Fetch historical data.
        data = stock.history(
            period=period,
            interval="1d"
        )

        # Reuse the shared calculation helper.
        return build_technical_indicators(symbol, data)

    except Exception as error:
        return {
            "symbol": symbol,
            "error": str(error)
        }


# ---------------------------------------------------------
# TOOL 6: COMBINED STOCK ANALYSIS
# ---------------------------------------------------------


@mcp.tool
def get_stock_analysis(symbol: str) -> dict:
    """
    Combine company information and technical indicators.

    Fetches company information and historical prices once
    and reuses the retrieved data for both outputs.
    """

    # Normalize the input symbol.
    symbol = symbol.strip().upper()

    if not symbol:
        return {
            "symbol": symbol,
            "error": "Stock symbol cannot be empty."
        }

    try:
        # Create one Yahoo Finance ticker object.
        stock = yf.Ticker(symbol)

        # -----------------------------------------
        # FETCH 1: Historical price data
        # -----------------------------------------

        historical_data = stock.history(
            period="6mo",
            interval="1d"
        )

        # Historical data also acts as our symbol check.
        if historical_data.empty:
            return {
                "symbol": symbol,
                "error": (
                    f"No price data found for '{symbol}'. "
                    "Check the ticker symbol and exchange suffix."
                )
            }

        # -----------------------------------------
        # FETCH 2: Company information
        # -----------------------------------------

        stock_information = stock.info

        if not stock_information or not stock_information.get("symbol"):
            return {
                "symbol": symbol,
                "error": (
                    "Historical prices are available, "
                    "but company information could not be retrieved."
                )
            }

        # -----------------------------------------
        # PROCESS 1: Company information
        # -----------------------------------------

        company_data = build_stock_info(
            symbol,
            stock_information
        )

        # -----------------------------------------
        # PROCESS 2: Technical indicators
        # -----------------------------------------

        technical_data = build_technical_indicators(
            symbol,
            historical_data
        )

        if "error" in technical_data:
            return technical_data

        # -----------------------------------------
        # FINAL COMBINED RESPONSE
        # -----------------------------------------

        return {
            "symbol": symbol,
            "company_information": company_data,
            "technical_indicators": technical_data
        }

    except Exception as error:
        return {
            "symbol": symbol,
            "error": str(error)
        }
