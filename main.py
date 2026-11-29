
import yfinance as yf
from fastmcp import FastMCP

# Create MCP server
mcp = FastMCP(name="Stock Research Server")


# Create MCP tool
@mcp.tool
def get_stock_info(symbol: str) -> dict:
    """
    Fetch basic stock information from Yahoo Finance.

    Example: BEL.NS, TCS.NS, RELIANCE.NS
    """

    try:
        # Connect to Yahoo Finance
        stock = yf.Ticker(symbol)

        # Fetch company information
        info = stock.info

        # Check whether information was returned
        if not info:
            return {
                "error": f"No stock information found for {symbol}"
            }

        # Return selected information
        return {
            "company_name": (
                info.get("longName")
                or info.get("shortName")
            ),
            "symbol": info.get("symbol", symbol),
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
            "industry": info.get("industry")
        }

    except Exception as error:
        return {
            "error": str(error),
            "symbol": symbol
        }


# Start MCP server
if __name__ == "__main__":
    mcp.run()
