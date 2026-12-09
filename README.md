[![CI](https://github.com/sandeepbhanja/Daemon/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/sandeepbhanja/Daemon/actions/workflows/ci.yml)
# Daemon

A small streaming client for OpenRouter chat completions, with a command-line
interface and a log-prob viewer.

## Requirements

- Python 3.11 or newer
- [uv](https://docs.astral.sh/uv/)
- An [OpenRouter](https://openrouter.ai) API key

## Project layout

| Path | Purpose |
| --- | --- |
| `__main__.py`, `cli.py` | The `daemon` command-line entry point (`chat` subcommand). |
| `wire/` | `DaemonClient`: SSE streaming, event parsing, retries, typed errors, and optional wire logging. |
| `hf/` | `HuggingFaceClient` (OpenAI SDK pointed at OpenRouter) and `LogProbViewer`. |
| `tests/wire/` | pytest suite for the wire layer. |
| `pyproject.toml`, `uv.lock` | Dependencies (runtime and a `dev` group for tests and linting) and the locked versions. |

## Setup

```
uv sync
```

This creates `.venv` and installs the locked runtime and dev dependencies. Run
commands with `uv run` (for example `uv run python -m ...`), or activate `.venv`
yourself.

Create a `.env` file in the project root:

```
OPENROUTER_API_KEY=your-key
```

`.env` is git-ignored. Never commit it or paste your key into source files.

Optionally, install the git hooks so commits are checked before they are made:

```
pre-commit install --hook-type pre-commit --hook-type commit-msg
```

## Command line

Send one prompt and stream the reply:

```
python __main__.py chat "Explain server-sent events in two sentences"
```

After the reply, the CLI prints the finish reason and token usage.

Add `--wire` to log to stderr what the client is doing: each request (the
Authorization header is masked), each stream event with its elapsed time, and
each retry with its delay and cause.

```
python __main__.py chat --wire "Hello"
```

Run `python __main__.py --help` or `python __main__.py chat --help` for all options.

## Python usage

```python
from wire.client import DaemonClient

client = DaemonClient()  # reads OPENROUTER_API_KEY
result = client.chat([{"role": "user", "content": "Hello"}])
print(result.text)
print(result.finish_reason, result.usage, result.completed)
```

`chat()` returns a `StreamResult` with `text`, `reasoning`, `finish_reason`,
`usage`, and `completed`.

To handle events as they arrive, use `stream_events()`. It yields `TextDelta`,
`ReasoningDelta`, `Finish`, `Usage`, and `Done` objects:

```python
from wire.client import DaemonClient
from wire.events import TextDelta

client = DaemonClient()
for event in client.stream_events([{"role": "user", "content": "Hello"}]):
    if isinstance(event, TextDelta):
        print(event.text, end="", flush=True)
```

Useful constructor options: `model`, `base_url`, `connection_timeout`,
`read_timeout`, `retry_policy` (a `RetryPolicy`), and `wire_log` (a `WireLog`).
`max_tokens` is passed to `chat()` and `stream_events()`.

### Errors and retries

All client errors subclass `DaemonError` (in `wire/errors.py`):

| Error | When it is raised | Retried |
| --- | --- | --- |
| `MissingApiKeyError` | No API key passed or set in the environment. | No |
| `BadRequestError` | HTTP 400, 413, 422, or other 4xx not listed below. | No |
| `AuthError` | HTTP 401 or 403. | No |
| `NotFoundError` | HTTP 404. | No |
| `RateLimitError` | HTTP 429. | Yes |
| `ServerError` | HTTP 5xx. | Yes |
| `DaemonTimeoutError` | The request timed out. | Yes |
| `DaemonConnectionError` | The connection could not be made. | Yes |
| `StreamInterruptedError` | The stream closed early or a transport error occurred mid-request. | Yes |
| `MalformedStreamError` | A stream payload was not valid JSON. | No |

Retryable errors are retried with randomized exponential backoff. The default
`RetryPolicy` allows 4 retries, starts at 0.5 s, and caps each delay at 30 s.
A `Retry-After` value from the server sets a minimum delay. Once any text has
been yielded, errors are not retried, so the caller never receives duplicate output.

## Log-prob viewer

Intended usage, from the project root:

```
python hf/logprob_viewer.py "your input text"
```

This sends the prompt with `logprobs=True` and `top_logprobs=5`, then writes the
full response to `logprob_output.json` in the current directory.

> **Known issue:** `hf/client.py` imports `wire.stream`, and `http_call` does not
> exist. Running the viewer currently fails with `ModuleNotFoundError: No module named 'wire'`
> before any request is sent.

## Tests

From the project root:

```
uv run pytest
```

To match CI, which also measures coverage of the `wire` package and fails below 95%:

```
uv run pytest tests -q --cov=wire --cov-report=term-missing --cov-fail-under=95
```

## Checks and contributing

CI (`.github/workflows/ci.yml`) runs on pushes to `master` and on pull requests,
on Python 3.13 and 3.14. It runs:

- `mypy`: strict type checking of the `wire` package (configured in `mypy.ini`).
- `ruff check .`: linting (configured in `ruff.toml`).
- The pytest suite with a 95% coverage gate on `wire`.

The pre-commit hooks run `ruff`, a YAML check, and `commitizen`, which requires
commit messages to follow the Conventional Commits format, for example
`fix: retry on stream interruption` or `docs: update README`.

Before opening a pull request, run `uv run mypy`, `uv run ruff check .`, and `uv run pytest` locally.
To change dependencies, use `uv add` / `uv remove` (add `--dev` for the dev group)
and commit the updated `uv.lock`.
