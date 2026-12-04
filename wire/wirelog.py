class WireLog:
    def __init__(self, write=print):
        self.write = write
    
    def request(self, method, url, headers=None, body=None):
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

    def event(self, event, elapsed):
        self.write(f"Event: {event} (elapsed: {elapsed:.2f}s)")

    def retry(self, attempt, error,     delay):
        self.write(f"Retry: attempt {attempt} after {delay:.2f}s due to error: {error}")
            
