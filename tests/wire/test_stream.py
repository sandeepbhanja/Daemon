from pathlib import Path

from wire.stream import iter_sse_data

FIXTURES = Path(__file__).parent / "fixtures"

def test_single_event() -> None:
    lines = ["data: x\n", "\n"]
    assert list(iter_sse_data(lines)) == ["x"]


def test_comment_line_is_skipped() -> None:
    lines = [": ping\n", "\n", "data: x\n", "\n"]
    assert list(iter_sse_data(lines)) == ["x"]


def test_done_marker_is_passed_through() -> None:
    lines = ["data: x\n", "\n", "data: [DONE]\n", "\n"]
    assert list(iter_sse_data(lines)) == ["x", "[DONE]"]


def test_unfinished_event_is_dropped() -> None:
    lines = ["data: x\n"]
    assert list(iter_sse_data(lines)) == []


def test_normal_fixture_event_count() -> None:
    path = FIXTURES / "normal.sse"
    with open(path, encoding="utf-8") as f:
        lines = f.readlines()
    expected = sum(1 for line in lines if line.startswith("data:"))
    assert len(list(iter_sse_data(lines))) == expected