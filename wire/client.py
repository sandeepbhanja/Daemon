import os
import time
from collections.abc import Callable, Iterator
from typing import Any

import httpx
from dotenv import load_dotenv

from wire.errors import (
    DaemonConnectionError,
    DaemonError,
    DaemonTimeoutError,
    MissingApiKeyError,
    StreamInterruptedError,
    error_from_response,
)
from wire.events import Done, Event, parse_payload
from wire.retry import RetryPolicy
from wire.stream import StreamAccumulator, StreamResult, iter_sse_data
from wire.wirelog import WireLog

load_dotenv()

class DaemonClient:
    def __init__(self, api_key: str | None=None, base_url: str = "https://openrouter.ai/api/v1/chat/completions",model: str = "recursive/flint-v1.0:free", connection_timeout: int = 30, read_timeout: int = 60,transport: httpx.BaseTransport | None = None,retry_policy: RetryPolicy | None = None, sleep: Callable[[float], object] = time.sleep,wire_log: WireLog | None = None) -> None:
        api_key = api_key or os.environ.get("OPENROUTER_API_KEY")
        if api_key is None:
            raise MissingApiKeyError("API key is required to initialize DaemonClient.")
        self.api_key = api_key
        self.base_url = base_url
        self.model = model
        self.connection_timeout = connection_timeout
        self.read_timeout = read_timeout
        self.http = httpx.Client(timeout=httpx.Timeout(connect=self.connection_timeout, read=self.read_timeout, write=self.read_timeout, pool=10),transport=transport)
        self.retry_policy = retry_policy or RetryPolicy()
        self.sleep = sleep
        self.wire_log = wire_log
        
    def _stream_once(self, messages: list[dict[str, Any]], max_tokens: int = 1024) -> Iterator[Event]:
        headers = {
            "Authorization": "Bearer " + self.api_key
        }
        
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens":max_tokens,
            "stream": True
        }
        
        try:
            is_event_done = False
            started = time.monotonic()
            if self.wire_log is not None:
                self.wire_log.request("POST", self.base_url, headers=headers, body=payload)
            with self.http.stream("POST",url=self.base_url,headers=headers,json=payload) as response:
                status_code = response.status_code
                
                if status_code != 200:
                    response.read()
                    raise error_from_response(status_code,response.text,response.headers)
                
                for data in iter_sse_data(response.iter_lines()):
                    events = parse_payload(data)
                    for event in events:
                        if isinstance(event,Done):
                            is_event_done = True
                        if self.wire_log is not None:
                            self.wire_log.event(event, time.monotonic() - started)
                        yield event
            
            if not is_event_done:
                raise StreamInterruptedError("Stream was interrupted. The stream was unexpectedly closed.",None,None)
            
        except httpx.TimeoutException as e:
            raise DaemonTimeoutError("Request timed out. The server did not respond within the specified timeout period.",None,None) from e
        except (httpx.ConnectError, httpx.NetworkError) as e:
            raise DaemonConnectionError("Connection error. Unable to connect to the server.",None,None) from e
        except httpx.RequestError as e:
            raise StreamInterruptedError("Request error. An error occurred while making the request.",None,None) from e
            
    def chat(self, messages: list[dict[str, Any]], max_tokens: int = 1024) -> StreamResult:
        stream_accumulator = StreamAccumulator()
        for event in self.stream_events(messages,max_tokens=max_tokens):
            stream_accumulator.add([event])
        return stream_accumulator.result()
            
    def stream_events(self, messages: list[dict[str, Any]], max_tokens: int = 1024) -> Iterator[Event]:
        attempt = 0
        yielded_any = False
        while True:
            try:
                for event in self._stream_once(messages,max_tokens=max_tokens):
                    yielded_any = True
                    yield event
                break  # Exit the loop if streaming is successful
            except DaemonError as e:
                if attempt >= self.retry_policy.max_retries or e.retryable is False or yielded_any:
                    raise
                delay = self.retry_policy.compute_delay(attempt, retry_after=e.retry_after)
                if self.wire_log is not None:
                    self.wire_log.retry(attempt, e, delay)
                self.sleep(delay)
                attempt += 1