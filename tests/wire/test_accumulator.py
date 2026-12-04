import json
from pathlib import Path

from wire.stream import accumulate

FIXTURES = Path(__file__).parent / "fixtures"


def read_lines(name):
    with open(FIXTURES / name, encoding="utf-8") as f:
        return f.readlines()


def json_chunks(lines):
    """Read the file's chunks directly with json, without using our parser."""
    for line in lines:
        if line.startswith("data: {"):
            yield json.loads(line[len("data: "):])


def expected_text(lines):
    text = ""
    for chunk in json_chunks(lines):
        for choice in chunk.get("choices", []):
            text += choice.get("delta", {}).get("content") or ""
    return text


def last_usage(lines):
    usage = None
    for chunk in json_chunks(lines):
        if chunk.get("usage"):
            usage = chunk["usage"]
    return usage


def test_normal_text_matches_the_file():
    lines = read_lines("normal.sse")
    result = accumulate(lines)
    assert result.text != ""
    assert result.text == expected_text(lines)


def test_normal_finish_usage_and_completed():
    lines = read_lines("normal.sse")
    result = accumulate(lines)
    usage = last_usage(lines)
    assert result.finish_reason == "stop"
    assert result.completed is True
    assert result.usage.prompt_tokens == usage["prompt_tokens"]
    assert result.usage.completion_tokens == usage["completion_tokens"]


def test_stream_without_done_is_not_completed():
    lines = [line for line in read_lines("normal.sse") if "[DONE]" not in line]
    result = accumulate(lines)
    assert result.completed is False


def test_length_finish_reason():
    result = accumulate(read_lines("length.sse"))
    assert result.finish_reason == "length"