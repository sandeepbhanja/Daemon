# Daemon

A small streaming client for OpenRouter chat completions, plus a log-prob viewer.

- `wire/` – `DaemonClient`: SSE streaming, event parsing, retries, typed errors.
- `hf/` – `HuggingFaceClient` (OpenAI SDK pointed at OpenRouter) and `LogProbViewer`.
- `tests/wire/` – pytest suite for the wire layer.

## Setup

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file:

```
OPENROUTER_API_KEY=your-key
```

## Usage

```python
from wire.client import DaemonClient

client = DaemonClient()  # reads OPENROUTER_API_KEY
```

Log-prob viewer:

```
cd hf
python logprob_viewer.py "your input text"
```

## Tests

```
pytest
```
