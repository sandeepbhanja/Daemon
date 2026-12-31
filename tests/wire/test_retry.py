from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import pytest

from wire.client import DaemonClient
from wire.errors import AuthError, ServerError, StreamInterruptedError
from wire.retry import RetryPolicy

FIXTURES = Path(__file__).parent / "fixtures"
MESSAGES = [{"role": "user", "content": "hi"}]


def normal_bytes() -> bytes:
    return (FIXTURES / "normal.sse").read_bytes()


def sse_response(content: bytes) -> httpx.Response:
    return httpx.Response(
        200, content=content, headers={"content-type": "text/event-stream"}
    )


def make_client(handler: Callable[[httpx.Request], httpx.Response], **kwargs: Any) -> tuple[DaemonClient, list[float]]:
    sleeps: list[float] = []
    client = DaemonClient(
        api_key="test-key",
        transport=httpx.MockTransport(handler),
        sleep=sleeps.append,
        **kwargs,
    )
    return client, sleeps


def error_response(status: int, headers: dict[str, str] | None=None) -> httpx.Response:
    body = {"error": {"message": "busy", "code": status}}
    return httpx.Response(status, json=body, headers=headers)


# ---- delay function ----

def test_delay_stays_between_zero_and_the_limit() -> None:
    policy = RetryPolicy(backoff_factor=0.5, max_delay=30)
    for attempt in range(10):
        limit = min(30, 0.5 * 2 ** attempt)
        for _ in range(50):
            assert 0 <= policy.compute_delay(attempt) <= limit


def test_delay_with_max_random_equals_the_limit() -> None:
    policy = RetryPolicy(backoff_factor=0.5, max_delay=30)
    assert policy.compute_delay(3, random_fn=lambda: 1.0) == 4.0


def test_delay_with_zero_random_is_zero() -> None:
    policy = RetryPolicy(backoff_factor=0.5, max_delay=30)
    assert policy.compute_delay(3, random_fn=lambda: 0.0) == 0.0


def test_delay_is_capped_by_max_delay() -> None:
    policy = RetryPolicy(backoff_factor=0.5, max_delay=30)
    assert policy.compute_delay(20, random_fn=lambda: 1.0) == 30


def test_retry_after_is_a_minimum() -> None:
    policy = RetryPolicy(backoff_factor=0.5, max_delay=30)
    assert policy.compute_delay(0, retry_after=7, random_fn=lambda: 1.0) == 7


def test_small_retry_after_does_not_lower_the_delay() -> None:
    policy = RetryPolicy(backoff_factor=0.5, max_delay=30)
    assert policy.compute_delay(3, retry_after=1, random_fn=lambda: 1.0) == 4.0


# ---- retry loop ----

def test_retries_then_succeeds() -> None:
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] <= 2:
            return error_response(503)
        return sse_response(normal_bytes())

    client, sleeps = make_client(handler)
    result = client.chat(MESSAGES)
    assert result.completed is True
    assert calls["n"] == 3
    assert len(sleeps) == 2


def test_401_is_not_retried() -> None:
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return error_response(401)

    client, sleeps = make_client(handler)
    with pytest.raises(AuthError):
        client.chat(MESSAGES)
    assert calls["n"] == 1
    assert sleeps == []


def test_gives_up_after_max_retries() -> None:
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return error_response(503)

    client, sleeps = make_client(handler, retry_policy=RetryPolicy(max_retries=2))
    with pytest.raises(ServerError):
        client.chat(MESSAGES)
    assert calls["n"] == 3
    assert len(sleeps) == 2


def test_429_waits_at_least_retry_after() -> None:
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            return error_response(429, headers={"retry-after": "7"})
        return sse_response(normal_bytes())

    client, sleeps = make_client(handler)
    client.chat(MESSAGES)
    assert len(sleeps) == 1
    assert sleeps[0] >= 7


def test_timeout_is_retried() -> None:
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            raise httpx.ReadTimeout("slow", request=request)
        return sse_response(normal_bytes())

    client, sleeps = make_client(handler)
    result = client.chat(MESSAGES)
    assert result.completed is True
    assert len(sleeps) == 1


def test_interrupted_before_any_event_is_retried() -> None:
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return sse_response(b"")

    client, _sleeps = make_client(handler, retry_policy=RetryPolicy(max_retries=2))
    with pytest.raises(StreamInterruptedError):
        list(client.stream_events(MESSAGES))
    assert calls["n"] == 3


def test_interrupted_after_events_is_not_retried() -> None:
    text = normal_bytes().decode("utf-8")
    cut = "".join(
        line for line in text.splitlines(keepends=True) if "[DONE]" not in line
    )
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return sse_response(cut.encode("utf-8"))

    client, sleeps = make_client(handler)
    with pytest.raises(StreamInterruptedError):
        list(client.stream_events(MESSAGES))
    assert calls["n"] == 1
    assert sleeps == []