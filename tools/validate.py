from dataclasses import dataclass

from pydantic import BaseModel, ValidationError

from tools.registry import ToolRegistry


@dataclass
class ToolCall:
    """A request to run a tool, with its arguments as a JSON string."""

    id: str
    name: str
    raw_argument: str


@dataclass
class ToolResult:
    """The outcome of a tool call. ``error_kind`` is None on success."""

    call_id: str
    ok: bool
    content: str
    error_kind: str | None


def validate(registry: ToolRegistry, call: ToolCall) -> BaseModel | ToolResult:
    """Check a tool call before running it.

    Args:
        registry: The tools that may be called.
        call: The requested tool name and its arguments as a JSON string.

    Returns:
        The arguments as an instance of the tool's model if they are valid.
        Otherwise a failed ``ToolResult`` whose ``error_kind`` is
        ``unknown_tool``, ``bad_json`` or ``invalid_arguments``.
    """
    list_of_existing_tools = ", ".join(registry.names())
    tool_name = call.name
    tool = registry.get(tool_name)
    if tool is None:
        return ToolResult(
            call.id,
            False,
            f"No tool with this name. Valid tools: {list_of_existing_tools}",
            "unknown_tool",
        )
    try:
        model = tool.model.model_validate_json(call.raw_argument)
    except ValidationError as e:
        first_error = e.errors()[0]
        content = ""
        for error in e.errors():
            content = (
                content
                + f"{'.'.join(map(str, error['loc'])) if len(error['loc']) > 0 else 'arguments'} : {error['msg']}"
                + "\n"
            )
        if first_error["type"] == "json_invalid":
            return ToolResult(call.id, False, content, "bad_json")
        return ToolResult(call.id, False, content, "invalid_arguments")
    return model
