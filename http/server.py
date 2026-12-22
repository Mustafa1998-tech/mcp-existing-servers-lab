"""FastMCP-style MCP server exposed over Streamable HTTP.

Note on names: in MCP Python SDK 2.x the high-level server class that was
called ``FastMCP`` is now ``MCPServer`` (``mcp.server.mcpserver``). It is
the same decorator-based "FastMCP" style API used in this lab.

Run it with:  python http\\server.py
Endpoint:     http://127.0.0.1:8000/mcp   (Streamable HTTP, not legacy SSE)
"""

from __future__ import annotations

import os
from datetime import datetime

from mcp.server.mcpserver import MCPServer

mcp = MCPServer(
    "MCP HTTP Demo Server",
    version="1.0.0",
    instructions=(
        "Educational MCP server used to demonstrate the Streamable HTTP "
        "transport. All tools are safe, local demonstrations."
    ),
)


@mcp.tool()
def get_server_info() -> dict[str, str]:
    """Return basic information about this MCP server."""
    host = os.getenv("MCP_HTTP_HOST", "127.0.0.1")
    port = os.getenv("MCP_HTTP_PORT", "8000")
    return {
        "name": "MCP HTTP Demo Server",
        "version": "1.0.0",
        "transport": "Streamable HTTP",
        "configured_endpoint": f"http://{host}:{port}/mcp",
    }


@mcp.tool()
def get_current_datetime() -> str:
    """Return the current local date and time in ISO 8601 format."""
    return datetime.now().astimezone().isoformat(timespec="seconds")


@mcp.tool()
def calculate_sum(a: float, b: float) -> float:
    """Add two numbers.

    Args:
        a: First number.
        b: Second number.
    """
    return a + b


@mcp.tool()
def get_learning_message(topic: str = "MCP") -> str:
    """Return a short learning message about a topic.

    Args:
        topic: A short topic name (1-80 characters).
    """
    cleaned = topic.strip()
    if not cleaned:
        raise ValueError("topic must not be empty")
    if len(cleaned) > 80:
        raise ValueError("topic must be at most 80 characters")
    return (
        f"Learning about {cleaned}: an MCP client discovers tools with "
        "list_tools() and executes them with call_tool()."
    )


def main() -> None:
    """Run the server on localhost only (never expose it publicly)."""
    host = os.getenv("MCP_HTTP_HOST", "127.0.0.1")
    port = int(os.getenv("MCP_HTTP_PORT", "8000"))

    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise SystemExit(
            "Refusing to bind outside localhost. This lab server must stay local."
        )

    print(f"Starting MCP Streamable HTTP server on http://{host}:{port}/mcp")
    print("Press Ctrl+C to stop.")
    # MCPServer.run("streamable-http") serves the current Streamable HTTP
    # transport (a single /mcp endpoint). It is NOT the legacy HTTP+SSE transport.
    mcp.run(transport="streamable-http", host=host, port=port)


if __name__ == "__main__":
    main()
