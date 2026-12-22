"""Small shared helpers used by every module in the lab.

The goal is to keep the clients focused on MCP concepts (transports,
sessions, tool discovery, tool calls) instead of repeating printing and
error-formatting code in each file.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path
from typing import Sequence

from dotenv import load_dotenv
from mcp.types import CallToolResult, TextContent, Tool

# The repository root is one level above ``shared/``.
PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent


def load_environment() -> None:
    """Load ``.env`` from the project root, if it exists.

    Existing environment variables are never overwritten, so a value set
    in PowerShell wins over the value in ``.env``.
    """
    load_dotenv(PROJECT_ROOT / ".env", override=False)


def configure_console() -> None:
    """Make Windows consoles print UTF-8 text (Arabic, emoji, ...) safely."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                # The stream may be redirected or already closed; ignore.
                pass


def print_header(title: str) -> None:
    """Print a readable section header."""
    print()
    print("=" * 70)
    print(title)
    print("=" * 70)


def print_step(step: str) -> None:
    """Print a small numbered/shaded step marker."""
    print(f"\n--- {step} ---")


def print_tools(tools: Sequence[Tool]) -> None:
    """Display the tools returned by ``list_tools()``."""
    if not tools:
        print("No tools were returned by the server.")
        return

    print(f"Discovered {len(tools)} tool(s):")
    for index, tool in enumerate(tools, start=1):
        description = tool.description or "(no description)"
        print(f"  {index}. {tool.name}")
        print(f"     {description}")


def tool_result_text(result: CallToolResult) -> str:
    """Turn an MCP ``CallToolResult`` into printable text."""
    parts: list[str] = []
    for block in result.content:
        if isinstance(block, TextContent):
            parts.append(block.text)
        else:
            parts.append(f"[{block.type} content]")

    if result.structured_content is not None:
        structured = json.dumps(result.structured_content, ensure_ascii=False, indent=2)
        parts.append(f"structured_content:\n{structured}")

    text = "\n".join(parts) if parts else "(the tool returned no content)"
    if result.is_error:
        return f"[TOOL ERROR]\n{text}"
    return text


def truncate(text: str, max_chars: int) -> str:
    """Limit long documentation output while making the cut obvious."""
    if max_chars <= 0 or len(text) <= max_chars:
        return text
    remaining = len(text) - max_chars
    return f"{text[:max_chars]}\n... [{remaining} more characters truncated]"


def describe_exception(exc: BaseException) -> str:
    """Flatten an ExceptionGroup (used by anyio task groups) into one line."""
    if isinstance(exc, BaseExceptionGroup):
        inner = "; ".join(describe_exception(child) for child in exc.exceptions)
        return f"{exc.__class__.__name__}({inner})"
    return f"{exc.__class__.__name__}: {exc}"


def npx_command(package: str, extra_args: Sequence[str] = ()) -> tuple[str, list[str]]:
    """Return the command/args needed to run an npm package through npx.

    On Windows ``npx`` is a ``.cmd`` script, so it must be started through
    ``cmd /c`` (this is also what Context7's official docs recommend).
    Returns ``(command, arguments)`` for ``StdioServerParameters``.
    """
    if shutil.which("npx") is None and shutil.which("npx.cmd") is None:
        raise RuntimeError(
            "npx was not found. Install Node.js (which includes npx) first."
        )

    if os.name == "nt":
        return "cmd", ["/c", "npx", "-y", package, *extra_args]
    return "npx", ["-y", package, *extra_args]
