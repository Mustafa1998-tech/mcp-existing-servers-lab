"""MCP client that talks to a server over the STDIO transport.

What happens here:
1. The client starts ``server.py`` as a *child process*.
2. MCP messages travel over that process's stdin/stdout.
3. An async ``ClientSession`` initializes the protocol, lists tools and
   calls them.
4. Leaving the ``async with`` blocks closes the session and stops the
   child process cleanly.
"""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

# Make ``shared.helpers`` importable when the script is run directly.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from mcp import ClientSession  # noqa: E402
from mcp.client.stdio import StdioServerParameters, stdio_client  # noqa: E402

from shared.helpers import (  # noqa: E402
    configure_console,
    describe_exception,
    load_environment,
    print_header,
    print_step,
    print_tools,
    tool_result_text,
)

SERVER_SCRIPT = Path(__file__).resolve().parent / "server.py"


async def run_stdio_lab() -> None:
    """Connect to the local demo server over STDIO and exercise its tools."""
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER_SCRIPT)],
        cwd=str(PROJECT_ROOT),
        env={**os.environ, "PYTHONUTF8": "1"},
    )

    print(f"Server subprocess command: {sys.executable} {SERVER_SCRIPT}")
    print("Transport: STDIO (the SDK connects to stdin/stdout of the child process)")

    # stdio_client starts the process and gives us the two MCP streams.
    async with stdio_client(server_params) as (read_stream, write_stream):
        # ClientSession speaks JSON-RPC over those streams.
        async with ClientSession(read_stream, write_stream) as session:
            print_step("1) Initialize the MCP session")
            init_result = await session.initialize()
            server_info = init_result.server_info
            print(f"Server: {server_info.name} {server_info.version}")
            print(f"Negotiated protocol version: {init_result.protocol_version}")

            print_step("2) Discover tools with list_tools()")
            tools_result = await session.list_tools()
            print_tools(tools_result.tools)

            print_step("3) Call a tool with call_tool(): add_numbers")
            sum_result = await session.call_tool("add_numbers", {"a": 7, "b": 5})
            print(tool_result_text(sum_result))

            print_step("4) Call a tool with call_tool(): echo")
            echo_result = await session.call_tool("echo", {"message": "Hello from STDIO"})
            print(tool_result_text(echo_result))

            print_step("5) Ask for a tool that does not exist (expected error)")
            print("(The server may log details to stderr; the client gets a clean error.)")
            try:
                unknown_result = await session.call_tool("does_not_exist", {})
                print(tool_result_text(unknown_result))
                if unknown_result.is_error:
                    print("Handled as expected: the server reported a tool error.")
            except Exception as exc:  # noqa: BLE001 - this is an error demo
                print(f"Handled as expected -> {describe_exception(exc)}")

            print_step("6) Send invalid arguments (expected error)")
            try:
                bad_result = await session.call_tool("echo", {"message": ""})
                print(tool_result_text(bad_result))
                if bad_result.is_error:
                    print("Handled as expected: argument validation rejected the call.")
            except Exception as exc:  # noqa: BLE001 - this is an error demo
                print(f"Handled as expected -> {describe_exception(exc)}")

    print("\nSession closed and server subprocess stopped.")


async def main() -> int:
    """Run the lab and turn connection failures into a friendly message."""
    try:
        await run_stdio_lab()
    except KeyboardInterrupt:
        return 130
    except Exception as exc:  # noqa: BLE001 - top-level connection guard
        print(f"\nSTDIO connection failed: {describe_exception(exc)}", file=sys.stderr)
        print(
            "Tip: check that the virtual environment is active and that "
            "stdio/server.py exists.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    configure_console()
    load_environment()
    print_header("MCP STDIO Transport Lab")
    raise SystemExit(asyncio.run(main()))
