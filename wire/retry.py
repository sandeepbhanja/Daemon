import random


class RetryPolicy:
    def __init__(self, max_retries=4, backoff_factor=0.5,max_delay=30):
        self.max_retries = max_retries
        self.backoff_factor = backoff_factor
        self.max_delay = max_delay

    def compute_delay(self,attempt,retry_after=None,random_fn=random.random):
        delay = random_fn() * min(self.max_delay, self.backoff_factor * 2 ** attempt)
        if retry_after:
            return max(delay,retry_after)
        return delay