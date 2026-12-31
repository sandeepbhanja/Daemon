import json

from pydantic import BaseModel

from tools.registry import ToolRegistry
from tools.validate import ToolCall, ToolResult, validate


def execute(registry: ToolRegistry, call: ToolCall) -> ToolResult:
    """Validate a tool call, run the tool and wrap what happens in a result.

    Args:
        registry: The tools that may be called.
        call: The requested tool name and its arguments as a JSON string.

    Returns:
        On success, the tool's return value as text, JSON-encoded unless it is
        already a string. On failure, the validation result, or an
        ``execution_error`` if the tool raised or its value cannot be encoded.
    """
    tool_result: BaseModel | ToolResult = validate(registry, call)

    if isinstance(tool_result, ToolResult):
        return tool_result

    tool = registry.get(call.name)
    assert tool is not None  # validate() already rejected unknown names

    # dict() keeps nested models as objects; model_dump() would turn them into dicts.
    try:
        result = tool.fn(**dict(tool_result))
        if not isinstance(result, str):
            result = json.dumps(result)
    except Exception as e:  # noqa: BLE001 - any tool failure becomes a result
        return ToolResult(call.id, False, f"{type(e).__name__}: {e}", "execution_error")

    return ToolResult(call.id, True, result, None)
