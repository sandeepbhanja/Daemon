import json
from collections.abc import Mapping
from typing import Any


class DaemonError(Exception):
    """Base class for all Daemon errors."""
    def __init__(self, message: str,status_code: int | None = None, retry_after: int | None = None,retryable: bool = False):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.retry_after = retry_after
        self.retryable = retryable

class MissingApiKeyError(DaemonError):
    """Raised when the API key is missing."""
    def __init__(self, message: str = "API key is missing. Please provide a valid API key.", status_code: int | None = None, retry_after: int | None = None):
        super().__init__(message, status_code=status_code, retry_after=retry_after, retryable=False)  # 401 Unauthorized

class BadRequestError(DaemonError):
    """Raised when the request is malformed or invalid."""
    def __init__(self, message: str = "Bad request. The request was malformed or invalid.",status_code: int = 400, retry_after: int | None = None):
        super().__init__(message, status_code=status_code, retry_after=retry_after, retryable=False)  # 400/413/422/4xxx Bad Request

class AuthError(DaemonError):
    """Raised when authentication fails."""
    def __init__(self, message: str = "Authentication failed. Please check your API key.", status_code: int = 403, retry_after: int | None = None):
        super().__init__(message, status_code=status_code, retry_after=retry_after, retryable=False) # 403/401 Forbidden

class NotFoundError(DaemonError):
    """Raised when the requested resource is not found."""
    def __init__(self, message: str = "Resource not found. The requested resource does not exist.", status_code: int = 404, retry_after: int | None = None):
        super().__init__(message, status_code=status_code, retry_after=retry_after, retryable=False)  # 404 Not Found

class RateLimitError(DaemonError):
    """Raised when the rate limit is exceeded."""
    def __init__(self, message: str = "Rate limit exceeded. Please wait before making more requests.", status_code: int = 429, retry_after: int | None = None):
        super().__init__(message, status_code=status_code, retry_after=retry_after, retryable=True)  # 429 Too Many Requests
        
class ServerError(DaemonError):
    """Raised when the server encounters an internal error."""
    def __init__(self, message: str = "Internal server error. Please try again later.", status_code: int = 500, retry_after: int | None = None):
        super().__init__(message, status_code=status_code, retry_after=retry_after, retryable=True)  # 500 Internal Server Error
        
class DaemonTimeoutError(DaemonError):
    """Raised when a request times out."""
    def __init__(self, message: str = "Request timed out. The server took too long to respond.", status_code: int | None = None, retry_after: int | None = None):
        super().__init__(message, status_code=status_code, retry_after=retry_after, retryable=True) 
        
class DaemonConnectionError(DaemonError):
    """Raised when there is a connection error."""
    def __init__(self, message: str = "Connection error. Unable to connect to the server.", status_code: int | None = None, retry_after: int | None = None):
        super().__init__(message, status_code=status_code, retry_after=retry_after, retryable=True)  # Connection Error

class StreamInterruptedError(DaemonError):
    """Raised when a streaming response is interrupted."""
    def __init__(self, message: str = "Streaming response interrupted. The stream was unexpectedly closed.", status_code: int | None = None, retry_after: int | None = None):
        super().__init__(message, status_code=status_code, retry_after=retry_after, retryable=True)  # Stream Interrupted

class MalformedStreamError(DaemonError):
    """Raised when a streaming response is malformed."""
    def __init__(self, message: str = "Malformed streaming response. The stream data is not in the expected format.", status_code: int | None = None, retry_after: int | None = None):
        super().__init__(message, status_code=status_code, retry_after=retry_after, retryable=False)  # Malformed Stream
        

def error_from_response(status_code: int, body: Any, headers: Mapping[str, str] | None = None) -> DaemonError:


        error: Any = None
        message: str | None = None

        try:
            body = json.loads(body) if isinstance(body, str) else body

        except json.JSONDecodeError:
            if status_code >=500 and status_code < 600:
                return ServerError(body[:200], status_code=status_code, retry_after=None)

            error = {"message": body[:200]} if isinstance(body, str) else {"message": "An unknown error occurred."}

        retry_after: int | None = None

        if headers is not None:
            for header in headers:
                if header.lower() == "retry-after":
                    raw_retry_after = headers.get(header)
                    retry_after = int(raw_retry_after) if raw_retry_after is not None and raw_retry_after.isdigit() else None
                    break
        
        if isinstance(body, dict):
            error = body.get("error", None)
            if error is None:
                error = body.get("choices", None)
                if error is not None and isinstance(error, list) and len(error) > 0:
                    error = error[0].get("message", None)
        else:
            error = {"message": body[:200]} if isinstance(body, str) else {"message": "An unknown error occurred."}
            
        if error is not None and isinstance(error, str):
            message = error
        elif error is not None and isinstance(error, dict):
            message = error.get("message", "An unknown error occurred.")

        if message is None:
            message = "An unknown error occurred."
        
        match status_code:
            case 400 | 413 | 422 :
                return BadRequestError(message, status_code=status_code, retry_after=None)
            case 401 | 403:
                return AuthError(message, status_code=status_code, retry_after=None)
            case 404:
                return NotFoundError(message, status_code=status_code, retry_after=None)
            case 429:
                return RateLimitError(message, status_code=status_code, retry_after=retry_after)
            case status_code if status_code >= 400 and status_code < 500:
                return BadRequestError(message, status_code=status_code, retry_after=None)
            case status_code if 500 <= status_code < 600:
                return ServerError(message, status_code=status_code, retry_after=None)
            case _:
                return DaemonError(message, status_code=status_code, retry_after=None)
