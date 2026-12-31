import argparse
import sys
from typing import Any

from wire.client import DaemonClient
from wire.errors import DaemonError
from wire.events import Finish, TextDelta, Usage
from wire.wirelog import WireLog


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="daemon")
    subparsers = parser.add_subparsers(dest="command", required=True)

    chat = subparsers.add_parser("chat", help="send one prompt and stream the reply")
    chat.add_argument("prompt", help="the user message to send")
    chat.add_argument("--wire", action="store_true", help="log requests, events and retries")
    return parser


def run_chat(args: argparse.Namespace) -> int:
    def log_line(line: str) -> None:
        print(line, file=sys.stderr, flush=True)

    client = DaemonClient(wire_log=WireLog(write=log_line)) if args.wire else DaemonClient()
    finish_reason = None
    usage = None
    messages: list[dict[str, Any]] = [{"role": "user", "content": args.prompt}]
    for event in client.stream_events(messages):
        if isinstance(event, TextDelta):
            print(event.text, end="", flush=True)
        elif isinstance(event, Finish):
            finish_reason = event.reason
        elif isinstance(event, Usage):
            usage = event
    print()
    print(f"finish reason: {finish_reason if finish_reason is not None else 'none (stream ended without a finish event)'}")
    if usage is not None:
        print(f"tokens: prompt={usage.prompt_tokens} completion={usage.completion_tokens} total={usage.total_tokens}")
    else:
        print("tokens: unknown")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "chat":
            return run_chat(args)
    except DaemonError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\ninterrupted", file=sys.stderr)
        return 130
    return 0
