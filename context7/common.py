"""Shared logic for the two Context7 clients (STDIO and HTTP).

Both transports expose the same two tools:
  * resolve-library-id -> find a Context7 library ID such as /angular/angular
  * query-docs         -> fetch documentation for that ID
"""

from __future__ import annotations

import os
import re

from mcp import ClientSession

from shared.helpers import (
    describe_exception,
    print_step,
    print_tools,
    tool_result_text,
    truncate,
)

CONTEXT7_HTTP_URL = "https://mcp.context7.com/mcp"
CONTEXT7_STDIO_PACKAGE = "@upstash/context7-mcp"

# (library name as the user knows it, question to ask Context7)
LIBRARY_REQUESTS: tuple[tuple[str, str], ...] = (
    ("Angular", "How do I create a standalone component with signals?"),
    ("ASP.NET Core", "How do I add custom middleware to the request pipeline?"),
    ("FastMCP", "How do I define a tool with type hints?"),
)

_LIBRARY_ID_RE = re.compile(r"Context7-compatible library ID:\s*(\S+)")
_FALLBACK_ID_RE = re.compile(r"^\s*-\s*(/[\w.-]+/[\w.-]+)\s*$", re.MULTILINE)


def get_context7_api_key() -> str | None:
    """Read the API key from the environment (loaded from .env)."""
    key = os.getenv("CONTEXT7_API_KEY", "").strip()
    return key or None


def extract_library_id(text: str) -> str | None:
    """Extract the best library ID from resolve-library-id output."""
    match = _LIBRARY_ID_RE.search(text)
    if match:
        return match.group(1)
    fallback = _FALLBACK_ID_RE.search(text)
    return fallback.group(1) if fallback else None


def explain_context7_error(exc: BaseException) -> str:
    """Add a useful hint to transport/authentication errors."""
    text = describe_exception(exc)
    lowered = text.lower()
    if "401" in text or "unauthorized" in lowered or "authentication" in lowered:
        return (
            f"{text}\nHint: the server rejected the credentials. Create a free key at "
            "https://context7.com/dashboard and set CONTEXT7_API_KEY in .env."
        )
    if "timeout" in lowered or "timed out" in lowered:
        return f"{text}\nHint: check your internet connection and try again."
    if "429" in text or "rate limit" in lowered:
        return (
            f"{text}\nHint: Context7 is rate-limiting you. Wait a minute or add "
            "CONTEXT7_API_KEY for higher limits."
        )
    return text


def _report_tool_error(result_text: str) -> None:
    print(f"Context7 returned an error:\n{result_text}")
    lowered = result_text.lower()
    if "401" in result_text or "unauthorized" in lowered or "api key" in lowered:
        print(
            "Hint: check CONTEXT7_API_KEY in .env "
            "(create one at https://context7.com/dashboard)."
        )
    elif "429" in result_text or "rate limit" in lowered:
        print("Hint: rate limited. Wait a minute or add CONTEXT7_API_KEY.")


async def run_context7_lab(session: ClientSession, max_chars: int) -> int:
    """Discover Context7 tools and fetch docs for every requested library.

    Returns 0 if every lookup succeeded, 1 otherwise.
    """
    print_step("1) Discover Context7 tools with list_tools()")
    tools_result = await session.list_tools()
    print_tools(tools_result.tools)

    available = {tool.name for tool in tools_result.tools}
    required = {"resolve-library-id", "query-docs"}
    missing = required - available
    if missing:
        print(f"Cannot continue: missing Context7 tools: {sorted(missing)}")
        return 1

    failures = 0
    for library_name, query in LIBRARY_REQUESTS:
        print()
        print("=" * 70)
        print(f"Library: {library_name}")
        print(f"Question: {query}")
        print("=" * 70)

        try:
            resolved = await session.call_tool(
                "resolve-library-id",
                {"libraryName": library_name, "query": query},
            )
            resolved_text = tool_result_text(resolved)
            if resolved.is_error:
                _report_tool_error(resolved_text)
                failures += 1
                continue

            library_id = extract_library_id(resolved_text)
            if library_id is None:
                print(f"No Context7 library ID found for '{library_name}'.")
                print("Try a more precise name, for example 'ASP.NET Core'.")
                failures += 1
                continue

            print(f"Resolved library ID: {library_id}")

            docs = await session.call_tool(
                "query-docs", {"libraryId": library_id, "query": query}
            )
            docs_text = tool_result_text(docs)
            if docs.is_error:
                _report_tool_error(docs_text)
                failures += 1
                continue

            print("\nDocumentation excerpt:")
            print(truncate(docs_text, max_chars))
        except Exception as exc:  # noqa: BLE001 - keep going for other libraries
            failures += 1
            print(f"Lookup failed for {library_name}: {explain_context7_error(exc)}")

    print()
    if failures:
        print(f"Finished with {failures} failed lookup(s).")
        return 1
    print("All documentation lookups succeeded.")
    return 0
