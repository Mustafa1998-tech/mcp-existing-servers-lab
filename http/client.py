"""MCP client that talks to a server over Streamable HTTP.

Start the server first (in another PowerShell window):

    python http\\server.py

Then run this client:

    python http\\client.py

Streamable HTTP uses one endpoint (here ``http://127.0.0.1:8000/mcp``).
It is the current HTTP transport and is different from the legacy
HTTP+SSE transport.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from mcp import ClientSession  # noqa: E402
from mcp.client.streamable_http import streamable_http_client  # noqa: E402

from shared.helpers import (  # noqa: E402
    configure_console,
    describe_exception,
    load_environment,
    print_header,
    print_step,
    print_tools,
    tool_result_text,
)

DEFAULT_URL = "http://127.0.0.1:8000/mcp"


async def run_http_lab(url: str) -> None:
    """Connect to the Streamable HTTP endpoint and exercise its tools."""
    print(f"Endpoint: {url}")
    print("Transport: Streamable HTTP (single MCP endpoint)")

    # The transport gives us the two MCP streams over HTTP.
    async with streamable_http_client(url) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            print_step("1) Initialize the MCP session")
            init_result = await session.initialize()
            server_info = init_result.server_info
            print(f"Server: {server_info.name} {server_info.version}")
            print(f"Negotiated protocol version: {init_result.protocol_version}")

            print_step("2) Discover tools with list_tools()")
            tools_result = await session.list_tools()
            print_tools(tools_result.tools)

            print_step("3) Call get_server_info")
            info = await session.call_tool("get_server_info", {})
            print(tool_result_text(info))

            print_step("4) Call get_current_datetime")
            now = await session.call_tool("get_current_datetime", {})
            print(tool_result_text(now))

            print_step("5) Call calculate_sum with 12.5 and 7.5")
            total = await session.call_tool("calculate_sum", {"a": 12.5, "b": 7.5})
            print(tool_result_text(total))

            print_step("6) Call get_learning_message")
            message = await session.call_tool(
                "get_learning_message", {"topic": "Streamable HTTP"}
            )
            print(tool_result_text(message))

            print_step("7) Call an unknown tool (expected error)")
            try:
                unknown = await session.call_tool("does_not_exist", {})
                print(tool_result_text(unknown))
                if unknown.is_error:
                    print("Handled as expected: the server reported a tool error.")
            except Exception as exc:  # noqa: BLE001 - this is an error demo
                print(f"Handled as expected -> {describe_exception(exc)}")

            print_step("8) Send invalid arguments (expected error)")
            try:
                bad = await session.call_tool("calculate_sum", {"a": 1})
                print(tool_result_text(bad))
                if bad.is_error:
                    print("Handled as expected: argument validation rejected the call.")
            except Exception as exc:  # noqa: BLE001 - this is an error demo
                print(f"Handled as expected -> {describe_exception(exc)}")

    print("\nSession closed.")


async def main(url: str) -> int:
    """Run the lab and turn connection failures into a friendly message."""
    try:
        await run_http_lab(url)
    except KeyboardInterrupt:
        return 130
    except Exception as exc:  # noqa: BLE001 - top-level connection guard
        print(f"\nHTTP connection failed: {describe_exception(exc)}", file=sys.stderr)
        print(
            "Tip: is the server running? Start it with: python http\\server.py",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    configure_console()
    load_environment()

    parser = argparse.ArgumentParser(description="MCP Streamable HTTP client")
    parser.add_argument(
        "--url",
        default=os.getenv("MCP_HTTP_URL", DEFAULT_URL),
        help=f"MCP endpoint (default: {DEFAULT_URL})",
    )
    args = parser.parse_args()

    print_header("MCP Streamable HTTP Transport Lab")
    raise SystemExit(asyncio.run(main(args.url)))
