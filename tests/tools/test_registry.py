import pytest

from tools.registry import ToolRegistry


def add(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b


def test_decorator_returns_the_original_function() -> None:
    registry = ToolRegistry()

    assert registry.tool(add) is add


def test_registered_tool_stores_its_details() -> None:
    registry = ToolRegistry()
    registry.tool(add)

    tool = registry.get("add")

    assert tool is not None
    assert tool.name == "add"
    assert tool.description == "Add two numbers."
    assert tool.fn is add
    assert list(tool.model.model_fields) == ["a", "b"]


def test_multiline_docstring_is_dedented() -> None:
    registry = ToolRegistry()

    @registry.tool
    def noop() -> None:
        """First line.

        Second line.
        """

    tool = registry.get("noop")

    assert tool is not None
    assert tool.description == "First line.\n\nSecond line."


def test_get_unknown_name_returns_none() -> None:
    assert ToolRegistry().get("missing") is None


def test_duplicate_name_is_rejected_and_first_tool_is_kept() -> None:
    registry = ToolRegistry()
    registry.tool(add)

    def other() -> None:
        """A different function with the same name."""

    other.__name__ = "add"

    with pytest.raises(ValueError, match="same name"):
        registry.tool(other)

    tool = registry.get("add")
    assert tool is not None
    assert tool.fn is add


def test_missing_docstring_is_rejected_and_nothing_is_registered() -> None:
    registry = ToolRegistry()

    def silent() -> None:
        pass

    with pytest.raises(ValueError, match="silent"):
        registry.tool(silent)

    assert registry.get("silent") is None


def test_missing_type_hint_is_rejected_and_nothing_is_registered() -> None:
    registry = ToolRegistry()

    def untyped(x) -> None:  # type: ignore[no-untyped-def]
        """Has no type hint."""

    with pytest.raises(TypeError):
        registry.tool(untyped)

    assert registry.get("untyped") is None


def test_registries_do_not_share_tools() -> None:
    first = ToolRegistry()
    first.tool(add)

    assert ToolRegistry().get("add") is None


def test_names_lists_registered_tools_in_order() -> None:
    registry = ToolRegistry()
    registry.tool(add)

    @registry.tool
    def noop() -> None:
        """Do nothing."""

    assert list(registry.names()) == ["add", "noop"]


def test_specs_describes_each_tool() -> None:
    registry = ToolRegistry()
    registry.tool(add)

    assert registry.specs() == [
        {
            "type": "function",
            "function": {
                "name": "add",
                "description": "Add two numbers.",
                "parameters": {
                    "additionalProperties": False,
                    "properties": {
                        "a": {"title": "A", "type": "integer"},
                        "b": {"title": "B", "type": "integer"},
                    },
                    "required": ["a", "b"],
                    "title": "add",
                    "type": "object",
                },
            },
        }
    ]


def test_specs_of_empty_registry_is_empty() -> None:
    assert ToolRegistry().specs() == []
