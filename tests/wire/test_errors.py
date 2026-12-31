import pytest

from wire.errors import (
    AuthError,
    BadRequestError,
    DaemonConnectionError,
    DaemonError,
    DaemonTimeoutError,
    MalformedStreamError,
    MissingApiKeyError,
    NotFoundError,
    RateLimitError,
    ServerError,
    StreamInterruptedError,
    error_from_response,
)
from wire.events import parse_payload


@pytest.mark.parametrize("status, cls, retryable", [
    (400, BadRequestError, False),
    (401, AuthError, False),
    (403, AuthError, False),
    (404, NotFoundError, False),
    (413, BadRequestError, False),
    (422, BadRequestError, False),
    (429, RateLimitError, True),
    (500, ServerError, True),
    (502, ServerError, True),
    (503, ServerError, True),
    (504, ServerError, True),
    (529, ServerError, True),
])
def test_status_mapping(status: int, cls: type[DaemonError], retryable: bool) -> None:
    body = f'{{"error":{{"message":"boom","code":{status}}}}}'
    err = error_from_response(status, body)
    assert type(err) is cls
    assert err.retryable is retryable
    assert err.status_code == status
    assert "boom" in str(err)


def test_unknown_4xx_is_not_retryable() -> None:
    err = error_from_response(418, '{"error":{"message":"teapot"}}')
    assert type(err) is BadRequestError
    assert err.retryable is False


def test_html_body_does_not_crash() -> None:
    err = error_from_response(502, "<html><body>Bad Gateway</body></html>")
    assert type(err) is ServerError
    assert err.retryable is True
    assert "Bad Gateway" in str(err)


def test_html_body_with_404_still_maps_to_not_found() -> None:
    err = error_from_response(404, "<html>Not here</html>")
    assert type(err) is NotFoundError


def test_error_field_as_plain_string() -> None:
    err = error_from_response(400, '{"error": "bad input"}')
    assert type(err) is BadRequestError
    assert "bad input" in str(err)


def test_message_taken_from_choices_when_no_error_key() -> None:
    body = '{"choices":[{"message":"content filtered"}]}'
    err = error_from_response(400, body)
    assert type(err) is BadRequestError
    assert "content filtered" in str(err)


def test_non_error_status_maps_to_generic_daemon_error() -> None:
    err = error_from_response(302, '{"error":{"message":"moved"}}')
    assert type(err) is DaemonError
    assert err.status_code == 302
    assert err.retryable is False
    assert "moved" in str(err)


def test_error_dict_without_message_has_a_message() -> None:
    err = error_from_response(400, '{"error":{"code":400}}')
    assert type(err) is BadRequestError
    assert str(err) not in ("", "None")


def test_body_without_error_key_has_a_message() -> None:
    err = error_from_response(500, "{}")
    assert type(err) is ServerError
    assert str(err) not in ("", "None")


def test_retry_after_header_is_read() -> None:
    body = '{"error":{"message":"slow down","code":429}}'
    err = error_from_response(429, body, {"retry-after": "7"})
    assert err.retry_after == 7


def test_retry_after_header_name_is_case_insensitive() -> None:
    body = '{"error":{"message":"slow down","code":429}}'
    err = error_from_response(429, body, {"Retry-After": "7"})
    assert err.retry_after == 7


def test_retry_after_not_a_number_is_none() -> None:
    body = '{"error":{"message":"slow down","code":429}}'
    err = error_from_response(429, body, {"retry-after": "tomorrow"})
    assert err.retry_after is None


def test_retry_after_missing_is_none() -> None:
    body = '{"error":{"message":"slow down","code":429}}'
    assert error_from_response(429, body).retry_after is None


@pytest.mark.parametrize("cls, retryable", [
    (DaemonTimeoutError, True),
    (DaemonConnectionError, True),
    (StreamInterruptedError, True),
    (MalformedStreamError, False),
    (MissingApiKeyError, False),
])
def test_local_errors_defaults(cls: type[DaemonError], retryable: bool) -> None:
    err = cls("x")
    assert isinstance(err, DaemonError)
    assert err.retryable is retryable


def test_invalid_json_payload_raises_typed_error() -> None:
    with pytest.raises(MalformedStreamError):
        parse_payload("this is not json")