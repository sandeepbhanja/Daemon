import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import pytest

from wire.client import DaemonClient
from wire.errors import (
    AuthError,
    DaemonConnectionError,
    DaemonTimeoutError,
    MalformedStreamError,
    MissingApiKeyError,
    RateLimitError,
    ServerError,
    StreamInterruptedError,
)
from wire.events import Done, TextDelta

FIXTURES = Path(__file__).parent / "fixtures"
MESSAGES = [{"role": "user", "content": "hi"}]


def make_client(handler: Callable[[httpx.Request], httpx.Response], **kwargs: Any) -> DaemonClient:
    return DaemonClient(
        api_key="test-key", transport=httpx.MockTransport(handler),sleep=lambda seconds: None, **kwargs
    )


def sse_response(content: bytes) -> httpx.Response:
    return httpx.Response(
        200, content=content, headers={"content-type": "text/event-stream"}
    )


def normal_bytes() -> bytes:
    return (FIXTURES / "normal.sse").read_bytes()


def test_chat_returns_full_answer() -> None:
    client = make_client(lambda request: sse_response(normal_bytes()))
    result = client.chat(MESSAGES, max_tokens=50)
    assert result.completed is True
    assert result.finish_reason == "stop"
    assert result.text != ""


def test_stream_events_yields_single_events() -> None:
    client = make_client(lambda request: sse_response(normal_bytes()))
    events = list(client.stream_events(MESSAGES))
    assert not any(isinstance(e, list) for e in events)
    assert any(isinstance(e, TextDelta) for e in events)
    assert isinstance(events[-1], Done)


def test_request_shape() -> None:
    seen: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["auth"] = request.headers["authorization"]
        seen["body"] = json.loads(request.content)
        return sse_response(normal_bytes())

    make_client(handler).chat(MESSAGES, max_tokens=7)
    assert seen["auth"] == "Bearer test-key"
    assert seen["body"]["stream"] is True
    assert seen["body"]["max_tokens"] == 7
    assert seen["body"]["messages"] == MESSAGES


def test_401_raises_auth_error() -> None:
    body = {"error": {"message": "bad key", "code": 401}}
    client = make_client(lambda request: httpx.Response(401, json=body))
    with pytest.raises(AuthError):
        client.chat(MESSAGES)


def test_server_error_message_is_kept() -> None:
    body = {"error": {"message": "key revoked by admin", "code": 401}}
    client = make_client(lambda request: httpx.Response(401, json=body))
    with pytest.raises(AuthError) as info:
        client.chat(MESSAGES)
    assert "key revoked by admin" in str(info.value)


def test_429_raises_rate_limit_with_retry_after() -> None:
    body = {"error": {"message": "slow down", "code": 429}}
    client = make_client(
        lambda request: httpx.Response(429, json=body, headers={"retry-after": "3"})
    )
    with pytest.raises(RateLimitError) as info:
        client.chat(MESSAGES)
    assert info.value.retry_after == 3
    assert info.value.retryable is True


def test_html_502_raises_server_error() -> None:
    client = make_client(
        lambda request: httpx.Response(502, text="<html>Bad Gateway</html>")
    )
    with pytest.raises(ServerError):
        client.chat(MESSAGES)


def test_stream_without_done_raises_interrupted() -> None:
    text = normal_bytes().decode("utf-8")
    cut = "".join(
        line for line in text.splitlines(keepends=True) if "[DONE]" not in line
    )
    client = make_client(lambda request: sse_response(cut.encode("utf-8")))
    with pytest.raises(StreamInterruptedError):
        list(client.stream_events(MESSAGES))


def test_read_timeout_maps_to_daemon_timeout() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("too slow", request=request)

    with pytest.raises(DaemonTimeoutError):
        make_client(handler).chat(MESSAGES)


def test_connect_error_maps_to_daemon_connection_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("no route", request=request)

    with pytest.raises(DaemonConnectionError):
        make_client(handler).chat(MESSAGES)


def test_dropped_connection_maps_to_stream_interrupted() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.RemoteProtocolError("peer closed connection", request=request)

    with pytest.raises(StreamInterruptedError):
        make_client(handler).chat(MESSAGES)


def test_broken_json_passes_through_as_malformed_stream_error() -> None:
    client = make_client(lambda request: sse_response(b"data: not json\n\n"))
    with pytest.raises(MalformedStreamError):
        list(client.stream_events(MESSAGES))


def test_missing_key_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    with pytest.raises(MissingApiKeyError):
        DaemonClient(api_key=None)