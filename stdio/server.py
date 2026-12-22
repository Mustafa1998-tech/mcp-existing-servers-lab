"""A tiny MCP server used by the STDIO client example.

This server is an ordinary MCP server. The only special thing is that it
is started by the client as a child process and speaks MCP over
stdin/stdout (the STDIO transport).

Important: an MCP STDIO server must never print logs to stdout, because
stdout carries the MCP protocol messages. Use stderr for logs if needed.
"""

from __future__ import annotations

import math

from mcp.server.mcpserver import MCPServer

mcp = MCPServer(
    "MCP STDIO Demo Server",
    version="1.0.0",
    instructions="Educational server used to demonstrate the MCP STDIO transport.",
)


@mcp.tool()
def echo(message: str) -> str:
    """Return the same message that was sent.

    Args:
        message: Text to echo back (1-500 characters).
    """
    cleaned = message.strip()
    if not cleaned:
        raise ValueError("message must not be empty")
    if len(cleaned) > 500:
        raise ValueError("message must be at most 500 characters")
    return cleaned


@mcp.tool()
def add_numbers(a: float, b: float) -> float:
    """Add two finite numbers and return the result.

    Args:
        a: First number.
        b: Second number.
    """
    if not (math.isfinite(a) and math.isfinite(b)):
        raise ValueError("both numbers must be finite")
    return a + b


@mcp.tool()
def get_server_info() -> dict[str, str]:
    """Return basic information about this demo server."""
    return {
        "name": "MCP STDIO Demo Server",
        "transport": "stdio (stdin/stdout of a child process)",
        "purpose": "education",
    }


if __name__ == "__main__":
    # The default transport of MCPServer is "stdio".
    mcp.run(transport="stdio")
