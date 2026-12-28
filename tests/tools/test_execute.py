import json

from pydantic import BaseModel

from tools.execute import execute
from tools.registry import ToolRegistry
from tools.validate import ToolCall, ToolResult


class Point(BaseModel):
    x: int


def make_registry() -> ToolRegistry:
    registry = ToolRegistry()

    @registry.tool
    def add(a: int, b: int = 1) -> int:
        """Add two numbers."""
        return a + b

    @registry.tool
    def greet(name: str) -> str:
        """Greet someone."""
        return f"hello {name}"

    @registry.tool
    def read_x(point: Point) -> int:
        """Read a point's x value."""
        return point.x

    @registry.tool
    def fail() -> None:
        """Always fails."""
        raise ValueError("disk full")

    @registry.tool
    def unserializable() -> object:
        """Return something JSON cannot hold."""
        return object()

    return registry


def run(name: str, raw: str) -> ToolResult:
    return execute(make_registry(), ToolCall("call-1", name, raw))


def test_non_string_result_is_encoded_as_json() -> None:
    result = run("add", '{"a": 2}')

    assert result == ToolResult("call-1", True, "3", None)
    assert json.loads(result.content) == 3


def test_string_result_is_not_quoted() -> None:
    assert run("greet", '{"name": "Ada"}').content == "hello Ada"


def test_nested_model_argument_reaches_the_tool_as_a_model() -> None:
    assert run("read_x", '{"point": {"x": 7}}') == ToolResult("call-1", True, "7", None)


def test_validation_failure_is_returned_without_running_the_tool() -> None:
    calls: list[int] = []
    registry = ToolRegistry()

    @registry.tool
    def record(value: int) -> None:
        """Record a value."""
        calls.append(value)

    result = execute(registry, ToolCall("call-1", "record", '{"value": "no"}'))

    assert result.error_kind == "invalid_arguments"
    assert calls == []


def test_unknown_tool_is_returned_as_a_result() -> None:
    assert run("missing", "{}").error_kind == "unknown_tool"


def test_exception_in_tool_is_returned_with_its_message() -> None:
    result = run("fail", "{}")

    assert result == ToolResult(
        "call-1", False, "ValueError: disk full", "execution_error"
    )


def test_unserializable_result_is_an_execution_error() -> None:
    result = run("unserializable", "{}")

    assert result.ok is False
    assert result.error_kind == "execution_error"
    assert result.content.startswith("TypeError: ")
