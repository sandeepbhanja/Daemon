"""Run every case in ``bad_calls.json`` through validate, execute and repair."""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.tools.demo_tools import r
from tools.execute import execute
from tools.repair import RepairTracker
from tools.validate import ToolCall, ToolResult, validate

CASES: list[dict[str, Any]] = json.loads(
    (Path(__file__).parent / "bad_calls.json").read_text()
)
IDS = [f"{i}-{case['expected_error']}" for i, case in enumerate(CASES)]


def bad_arguments(case: dict[str, Any]) -> set[str]:
    """Names of the arguments that differ from the expected call."""
    sent = json.loads(case["raw_arguments"])
    wanted = case["expected"]["arguments"]
    return {
        key
        for key in sent.keys() | wanted.keys()
        if key not in sent or key not in wanted or sent[key] != wanted[key]
    }


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_bad_call_is_rejected_with_a_useful_message(case: dict[str, Any]) -> None:
    result = execute(r, ToolCall("c1", case["name"], case["raw_arguments"]))

    assert (result.call_id, result.ok) == ("c1", False)
    assert result.error_kind == case["expected_error"]
    if result.error_kind == "unknown_tool":
        assert result.content == (
            "No tool with this name. Valid tools: read_file, search_notes, set_timer"
        )
    elif result.error_kind == "bad_json":
        assert result.content.startswith("arguments : Invalid JSON: ")
    else:
        named = {line.split(" : ")[0] for line in result.content.splitlines()}
        assert named == bad_arguments(case)


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_expected_call_runs(case: dict[str, Any]) -> None:
    name = case["expected"]["name"]
    arguments = case["expected"]["arguments"]

    result = execute(r, ToolCall("c1", name, json.dumps(arguments)))

    assert (result.ok, result.error_kind) == (True, None)
    for value in arguments.values():
        assert str(value) in result.content


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_repair_advice_is_added_to_the_error(case: dict[str, Any]) -> None:
    error = validate(r, ToolCall("c1", case["name"], case["raw_arguments"]))
    assert isinstance(error, ToolResult)

    advised = RepairTracker().record(error)

    assert advised.content == f"{error.content}\nSend the corrected call."
    assert advised.error_kind == error.error_kind
