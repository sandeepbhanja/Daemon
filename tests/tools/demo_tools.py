"""Demo tools that the cases in ``bad_calls.json`` call."""

from typing import Annotated, Literal

from pydantic import Field

from tools.registry import ToolRegistry

r = ToolRegistry()


@r.tool
def read_file(path: str, max_lines: Annotated[int, Field(ge=1, le=1000)] = 100) -> str:
    """Read a text file and return its first lines."""
    return f"first {max_lines} lines of {path}"


@r.tool
def search_notes(query: str, sort: Literal["relevance", "date"]) -> str:
    """Search the user's notes, ordered by relevance or by date."""
    return f"notes matching {query}, sorted by {sort}"


@r.tool
def set_timer(minutes: Annotated[int, Field(ge=1, le=180)], label: str) -> str:
    """Start a countdown timer with a label."""
    return f"timer {label} set for {minutes} minutes"
