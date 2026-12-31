from collections.abc import Callable
from pathlib import Path

import httpx
import pytest

from wire.client import DaemonClient
from wire.errors import DaemonError
from wire.events import TextDelta
from wire.wirelog import WireLog

FIXTURES = Path(__file__).parent / "fixtures"
SECRET = "test-key"


def make_log() -> tuple[WireLog, list[str]]:
    lines: list[str] = []
    return WireLog(write=lines.append), lines


# ---------- WireLog on its own ----------

def test_request_logs_method_and_url() -> None:
    log, lines = make_log()
    log.request("POST", "https://example.test/v1", headers=None, body=None)
    assert "POST" in lines[0]
    assert "https://example.test/v1" in lines[0]


def test_request_hides_authorization_value() -> None:
    log, lines = make_log()
    log.request("POST", "https://x.test", headers={"Authorization": "Bearer " + SECRET}, body=None)
    output = "\n".join(lines)
    assert SECRET not in output
    assert "Bearer ***" in output


@pytest.mark.parametrize("name", ["Authorization", "authorization", "AUTHORIZATION"])
def test_redaction_ignores_header_name_case(name: str) -> None:
    log, lines = make_log()
    log.request("POST", "https://x.test", headers={name: "Bearer " + SECRET}, body=None)
    output = "\n".join(lines)
    assert SECRET not in output
    assert name in output  # key keeps the exact spelling that was sent


def test_request_does_not_invent_authorization_header() -> None:
    log, lines = make_log()
    log.request("POST", "https://x.test", headers={"X-Test": "1"}, body=None)
    output = "\n".join(lines).lower()
    assert "authorization" not in output
    assert "x-test" in output


def test_request_does_not_change_the_real_headers() -> None:
    log, _ = make_log()
    headers = {"Authorization": "Bearer " + SECRET}
    log.request("POST", "https://x.test", headers=headers, body=None)
    assert headers["Authorization"] == "Bearer " + SECRET


def test_request_logs_the_body() -> None:
    log, lines = make_log()
    log.request("POST", "https://x.test", headers=None, body={"model": "m1", "stream": True})
    output = "\n".join(lines)
    assert "m1" in output


def test_event_logs_event_and_elapsed_time() -> None:
    log, lines = make_log()
    log.event(TextDelta("hi"), 1.234)
    assert "TextDelta" in lines[0]
    assert "1.23" in lines[0]


def test_retry_logs_attempt_delay_and_error() -> None:
    log, lines = make_log()
    log.retry(2, DaemonError("boom"), 0.75)
    assert "2" in lines[0]
    assert "0.75" in lines[0]
    assert "boom" in lines[0]


def test_default_writer_prints(capsys: pytest.CaptureFixture[str]) -> None:
    WireLog().event(TextDelta("hi"), 0.0)
    assert "TextDelta" in capsys.readouterr().out


# ---------- WireLog inside DaemonClient ----------

def sse_response(name: str="normal.sse") -> httpx.Response:
    return httpx.Response(200, content=(FIXTURES / name).read_bytes())


def make_client(handler: Callable[[httpx.Request], httpx.Response], log: WireLog) -> DaemonClient:
    return DaemonClient(
        api_key=SECRET,
        transport=httpx.MockTransport(handler),
        sleep=lambda seconds: None,
        wire_log=log,
    )


def test_client_logs_request_and_every_event() -> None:
    log, lines = make_log()
    client = make_client(lambda request: sse_response(), log)

    events = list(client.stream_events([{"role": "user", "content": "hi"}]))

    assert sum(line.startswith("Request:") for line in lines) == 1
    assert sum(line.startswith("Event:") for line in lines) == len(events)


def test_client_never_logs_the_api_key() -> None:
    log, lines = make_log()
    client = make_client(lambda request: sse_response(), log)
    client.chat([{"role": "user", "content": "hi"}])
    assert SECRET not in "\n".join(lines)


def test_client_logs_each_attempt_and_each_retry() -> None:
    log, lines = make_log()
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(502, text="bad gateway")
        return sse_response()

    client = make_client(handler, log)
    client.chat([{"role": "user", "content": "hi"}])

    assert sum(line.startswith("Request:") for line in lines) == 2
    assert sum(line.startswith("Retry:") for line in lines) == 1


def test_client_works_without_a_wire_log() -> None:
    client = DaemonClient(
        api_key=SECRET,
        transport=httpx.MockTransport(lambda request: sse_response()),
        sleep=lambda seconds: None,
    )
    result = client.chat([{"role": "user", "content": "hi"}])
    assert result.completed