"""Context7 MCP client over Streamable HTTP.

Endpoint: https://mcp.context7.com/mcp

Authentication (optional but recommended) uses a Bearer header:
    Authorization: Bearer <CONTEXT7_API_KEY>

The key is read from ``CONTEXT7_API_KEY`` (environment or ``.env``).
It is never printed and never hardcoded.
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
from mcp.client.streamable_http import (  # noqa: E402
    create_mcp_http_client,
    streamable_http_client,
)

from context7.common import (  # noqa: E402
    CONTEXT7_HTTP_URL,
    explain_context7_error,
    get_context7_api_key,
    run_context7_lab,
)
from shared.helpers import (  # noqa: E402
    configure_console,
    load_environment,
    print_header,
)


async def run(max_chars: int) -> int:
    """Connect to Context7's hosted MCP endpoint and fetch documentation."""
    api_key = get_context7_api_key()
    if api_key is None:
        print("CONTEXT7_API_KEY is not set: trying anonymous access (lower limits).")
        headers = None
    else:
        print("Using CONTEXT7_API_KEY from the environment (value hidden).")
        headers = {"Authorization": f"Bearer {api_key}"}

    print(f"Endpoint: {CONTEXT7_HTTP_URL}")
    print("Transport: Streamable HTTP")

    # create_mcp_http_client builds an httpx2 client with MCP-safe defaults.
    async with create_mcp_http_client(headers=headers) as http_client:
        async with streamable_http_client(
            CONTEXT7_HTTP_URL, http_client=http_client
        ) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                init_result = await session.initialize()
                info = init_result.server_info
                print(f"Connected to Context7: {info.name} {info.version}")
                return await run_context7_lab(session, max_chars)


async def main(max_chars: int) -> int:
    try:
        return await run(max_chars)
    except KeyboardInterrupt:
        return 130
    except Exception as exc:  # noqa: BLE001 - top-level connection guard
        print("\nContext7 HTTP connection failed:", file=sys.stderr)
        print(explain_context7_error(exc), file=sys.stderr)
        print(
            "Tip: check your internet connection and the CONTEXT7_API_KEY value.",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    configure_console()
    load_environment()

    parser = argparse.ArgumentParser(description="Context7 MCP client (Streamable HTTP)")
    parser.add_argument(
        "--max-chars",
        type=int,
        default=int(os.getenv("CONTEXT7_MAX_CHARS", "3500")),
        help="Maximum characters of documentation to print per library",
    )
    args = parser.parse_args()

    print_header("Context7 MCP Lab - Streamable HTTP transport")
    raise SystemExit(asyncio.run(main(args.max_chars)))
