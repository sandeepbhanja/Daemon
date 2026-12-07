import random
from collections.abc import Callable


class RetryPolicy:
    def __init__(self, max_retries: int = 4, backoff_factor: float = 0.5, max_delay: float = 30) -> None:
        self.max_retries = max_retries
        self.backoff_factor = backoff_factor
        self.max_delay = max_delay

    def compute_delay(self, attempt: int, retry_after: int | None = None, random_fn: Callable[[], float] = random.random) -> float:
        delay: float = random_fn() * min(self.max_delay, self.backoff_factor * 2 ** attempt)
        if retry_after:
            return max(delay,retry_after)
        return delay