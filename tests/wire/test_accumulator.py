import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from wire.stream import accumulate

FIXTURES = Path(__file__).parent / "fixtures"


def read_lines(name: str) -> list[str]:
    with open(FIXTURES / name, encoding="utf-8") as f:
        return f.readlines()


def json_chunks(lines: list[str]) -> Iterator[Any]:
    """Read the file's chunks directly with json, without using our parser."""
    for line in lines:
        if line.startswith("data: {"):
            yield json.loads(line[len("data: "):])


def expected_text(lines: list[str]) -> str:
    text = ""
    for chunk in json_chunks(lines):
        for choice in chunk.get("choices", []):
            text += choice.get("delta", {}).get("content") or ""
    return text


def last_usage(lines: list[str]) -> Any:
    usage = None
    for chunk in json_chunks(lines):
        if chunk.get("usage"):
            usage = chunk["usage"]
    return usage


def test_normal_text_matches_the_file() -> None:
    lines = read_lines("normal.sse")
    result = accumulate(lines)
    assert result.text != ""
    assert result.text == expected_text(lines)


def test_normal_finish_usage_and_completed() -> None:
    lines = read_lines("normal.sse")
    result = accumulate(lines)
    usage = last_usage(lines)
    assert result.finish_reason == "stop"
    assert result.completed is True
    assert result.usage is not None
    assert result.usage.prompt_tokens == usage["prompt_tokens"]
    assert result.usage.completion_tokens == usage["completion_tokens"]


def test_stream_without_done_is_not_completed() -> None:
    lines = [line for line in read_lines("normal.sse") if "[DONE]" not in line]
    result = accumulate(lines)
    assert result.completed is False


def test_length_finish_reason() -> None:
    result = accumulate(read_lines("length.sse"))
    assert result.finish_reason == "length"