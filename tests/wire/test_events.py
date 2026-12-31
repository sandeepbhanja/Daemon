from wire.events import (
    Done,
    Finish,
    ReasoningDelta,
    TextDelta,
    Usage,
    parse_payload,
)


def test_reasoning_chunk() -> None:
    payload = '{"choices":[{"index":0,"delta":{"content":"","role":"assistant","reasoning":"Okay"},"finish_reason":null}]}'
    assert parse_payload(payload) == [ReasoningDelta("Okay")]


def test_text_chunk_keeps_a_single_space() -> None:
    payload = '{"choices":[{"index":0,"delta":{"content":" ","role":"assistant"},"finish_reason":null}]}'
    assert parse_payload(payload) == [TextDelta(" ")]


def test_last_chunk_has_finish_and_usage() -> None:
    payload = '{"choices":[{"index":0,"delta":{"content":"","role":"assistant"},"finish_reason":"stop"}],"usage":{"prompt_tokens":4,"completion_tokens":179,"total_tokens":183}}'
    assert parse_payload(payload) == [Finish("stop"), Usage(4, 179, 183)]


def test_chunk_with_nothing_useful() -> None:
    payload = '{"choices":[{"index":0,"delta":{"content":"","role":"assistant","reasoning":null},"finish_reason":null}]}'
    assert parse_payload(payload) == []


def test_usage_only_chunk_with_empty_choices() -> None:
    payload = '{"choices":[],"usage":{"prompt_tokens":1,"completion_tokens":2,"total_tokens":3}}'
    assert parse_payload(payload) == [Usage(1, 2, 3)]


def test_done_marker() -> None:
    assert parse_payload("[DONE]") == [Done()]