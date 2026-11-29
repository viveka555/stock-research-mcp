
import yfinance as yf

# Test with Bharat Electronics
symbol = "BEL.NS"

# Create Yahoo Finance ticker
ticker = yf.Ticker(symbol)

# Retrieve company information
stock_info = ticker.info

# Print important fields
print("Company:", stock_info.get("longName"))
print("Short Name:", stock_info.get("shortName"))
print("Current Price:", stock_info.get("currentPrice"))
print("Regular Market Price:", stock_info.get("regularMarketPrice"))
print("Previous Close:", stock_info.get("previousClose"))
print("Market Cap:", stock_info.get("marketCap"))
print("Sector:", stock_info.get("sector"))
print("Industry:", stock_info.get("industry"))

# Check whether Yahoo returned any information
print("\nTotal fields returned:", len(stock_info))
