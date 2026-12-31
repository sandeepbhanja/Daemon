import inspect
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel

from tools.schema import build_model


@dataclass
class Tool:
    """A registered tool.

    Attributes:
        name: The function's name, used to look the tool up.
        description: The function's docstring.
        model: Pydantic model that validates the tool's arguments.
        fn: The function itself.
    """

    name: str
    description: str
    model: type[BaseModel]
    fn: Callable[..., Any]


class ToolRegistry:
    """Holds the available tools, keyed by name.

    Register a function with the ``tool`` decorator::

        registry = ToolRegistry()

        @registry.tool
        def add(a: int, b: int) -> int:
            '''Add two numbers.'''
            return a + b
    """

    def __init__(self) -> None:
        self.tool_registry: dict[str, Tool] = {}

    def tool(self, fn: Callable[..., Any]) -> Callable[..., Any]:
        """Register a function as a tool.

        Args:
            fn: The function to register. It needs a docstring, a type hint on
                every parameter, and a name no other tool here uses.

        Returns:
            ``fn`` unchanged, so it can still be called directly.

        Raises:
            ValueError: If the name is taken or there is no docstring.
            TypeError: If a parameter has no type hint.
        """
        if fn.__name__ in self.tool_registry:
            raise ValueError("Tool with same name already exist")

        description = inspect.getdoc(fn)
        if description is None:
            raise ValueError(f"No description for tool {fn.__name__}")

        tool = Tool(fn.__name__, description, build_model(fn), fn)

        self.tool_registry[tool.name] = tool

        return fn

    def get(self, name: str) -> Tool | None:
        """Look up a tool by name.

        Args:
            name: The name of the registered function.

        Returns:
            The matching ``Tool``, or ``None`` if there is none.
        """
        if name in self.tool_registry:
            return self.tool_registry[name]

        return None

    def names(self) -> dict[str, Tool]:
        """Return the registered tools keyed by name, in registration order."""
        return self.tool_registry

    def specs(self) -> list[dict[str, Any]]:
        """Describe every tool in the chat completions ``tools`` format.

        Returns:
            One ``function`` entry per tool, in registration order. Its
            ``parameters`` is the JSON schema of the tool's model.
        """
        specs: list[dict[str, Any]] = []

        for key, value in self.tool_registry.items():
            specs.append(
                {
                    "type": "function",
                    "function": {
                        "name": key,
                        "description": value.description,
                        "parameters": value.model.model_json_schema(),
                    },
                }
            )

        return specs
