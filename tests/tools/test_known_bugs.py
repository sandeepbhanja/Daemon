"""Bugs that are not fixed yet. Each test starts to fail once its bug is fixed."""

import pytest

from tools.execute import execute
from tools.registry import ToolRegistry
from tools.validate import ToolCall


@pytest.mark.xfail(strict=True, reason="*args is registered but can never be run")
def test_var_positional_parameter_is_rejected() -> None:
    def total(*items: int) -> int:
        """Add numbers."""
        return sum(items)

    with pytest.raises(TypeError):
        ToolRegistry().tool(total)


@pytest.mark.xfail(strict=True, reason="**kwargs is advertised as one argument")
def test_var_keyword_parameter_is_rejected() -> None:
    def total(**extra: int) -> int:
        """Add numbers."""
        return sum(extra.values())

    with pytest.raises(TypeError):
        ToolRegistry().tool(total)


@pytest.mark.xfail(strict=True, reason="pydantic silently drops the parameter")
def test_underscore_parameter_is_not_silently_dropped() -> None:
    def lookup(_key: str) -> str:
        """Look up a key."""
        return _key

    with pytest.raises(TypeError):
        ToolRegistry().tool(lookup)


@pytest.mark.xfail(strict=True, reason="pydantic silently drops the parameter")
def test_model_config_parameter_is_not_silently_dropped() -> None:
    def configure(model_config: str) -> str:
        """Set the config."""
        return model_config

    with pytest.raises(TypeError):
        ToolRegistry().tool(configure)


@pytest.mark.xfail(strict=True, reason="NaN is sent on, but it is not valid JSON")
def test_nan_result_is_an_execution_error() -> None:
    registry = ToolRegistry()

    @registry.tool
    def ratio() -> float:
        """Return a ratio."""
        return float("nan")

    result = execute(registry, ToolCall("c1", "ratio", "{}"))

    assert result.error_kind == "execution_error"
