from stock_research.mcp_instance import mcp

# Import tools to register them with the shared MCP instance.
import stock_research.tools  # noqa: E402, F401


if __name__ == "__main__":
    mcp.run()