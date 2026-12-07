from collections.abc import Callable, Mapping


class WireLog:
    def __init__(self, write: Callable[[str], object] = print) -> None:
        self.write = write

    def request(self, method: str, url: str, headers: Mapping[str, str] | None = None, body: object = None) -> None:
        self.write(f"Request: {method} {url}")
        if headers:
            temp_headers = {k: v for k, v in headers.items()}
            for key in temp_headers:
                if key.lower() == "authorization":
                    temp_headers[key] = "Bearer ***"
                    break
            self.write(f"Headers: {temp_headers}")
        if body:
            self.write(f"Body: {body}")

    def event(self, event: object, elapsed: float) -> None:
        self.write(f"Event: {event} (elapsed: {elapsed:.2f}s)")

    def retry(self, attempt: int, error: object, delay: float) -> None:
        self.write(f"Retry: attempt {attempt} after {delay:.2f}s due to error: {error}")
            
