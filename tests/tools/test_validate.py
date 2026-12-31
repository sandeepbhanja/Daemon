from pydantic import BaseModel

from tools.registry import ToolRegistry
from tools.validate import ToolCall, ToolResult, validate


def make_registry() -> ToolRegistry:
    registry = ToolRegistry()

    @registry.tool
    def add(a: int, b: int = 1) -> int:
        """Add two numbers."""
        return a + b

    @registry.tool
    def total(values: list[int]) -> int:
        """Sum a list."""
        return sum(values)

    return registry


def run(name: str, raw: str) -> BaseModel | ToolResult:
    return validate(make_registry(), ToolCall("call-1", name, raw))


def failure(name: str, raw: str) -> ToolResult:
    result = run(name, raw)

    assert isinstance(result, ToolResult)
    assert result.call_id == "call-1"
    assert result.ok is False
    return result


def test_valid_arguments_return_a_model() -> None:
    result = run("add", '{"a": 2}')

    assert isinstance(result, BaseModel)
    assert result.model_dump() == {"a": 2, "b": 1}


def test_unknown_tool_lists_the_valid_names() -> None:
    result = failure("missing", "{}")

    assert result.error_kind == "unknown_tool"
    assert result.content == "No tool with this name. Valid tools: add, total"


def test_broken_json_is_reported_as_bad_json() -> None:
    result = failure("add", '{"a": ')

    assert result.error_kind == "bad_json"
    assert result.content.startswith("arguments : ")


def test_every_invalid_argument_is_listed() -> None:
    result = failure("add", '{"a": "2", "c": 3}')

    assert result.error_kind == "invalid_arguments"
    assert result.content == (
        "a : Input should be a valid integer\nc : Extra inputs are not permitted\n"
    )


def test_error_inside_a_list_names_the_position() -> None:
    result = failure("total", '{"values": [1, "x"]}')

    assert result.error_kind == "invalid_arguments"
    assert result.content == "values.1 : Input should be a valid integer\n"


def test_non_object_arguments_are_rejected() -> None:
    result = failure("add", "[1, 2]")

    assert result.error_kind == "invalid_arguments"
    assert result.content.startswith("arguments : ")
