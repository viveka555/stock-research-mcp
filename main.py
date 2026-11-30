
# Import the MCP server.
from stock_research.server import mcp

# Import tools to register them with the server.
import stock_research.tools 


# Start the MCP server.
if __name__ == "__main__":
    mcp.run()
