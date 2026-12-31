import inspect
from collections.abc import Callable
from typing import Any, get_type_hints

from pydantic import BaseModel, ConfigDict, create_model


def build_model(fn: Callable[..., Any]) -> type[BaseModel]:
    """Build a Pydantic model that describes a function's parameters.

    Each parameter becomes a model field with the same name and type hint.
    Parameters without a default are required. ``Annotated`` metadata is
    preserved, so it can carry field descriptions and constraints.

    The model is strict (no type coercion) and rejects unknown fields, so
    bad arguments fail validation instead of being silently converted or
    dropped.

    Args:
        fn: The function to model. Every parameter must have a type hint.

    Returns:
        A ``BaseModel`` subclass named after ``fn``.

    Raises:
        TypeError: If a parameter has no type hint.
    """
    fields: dict[str, Any] = {}
    hints = get_type_hints(fn, include_extras=True)
    sig = inspect.signature(fn)
    for name, param in sig.parameters.items():
        if name not in hints:
            raise TypeError(f"error function name {fn.__name__} for the params {name}")
        fields[name] = (
            hints[name],
            param.default if param.default is not param.empty else ...,
        )
    return create_model(
        fn.__name__, __config__=ConfigDict(strict=True, extra="forbid"), **fields
    )
