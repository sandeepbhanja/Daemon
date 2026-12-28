import pytest

from tools.repair import RepairTracker
from tools.validate import ToolResult

BAD_KINDS = ["unknown_tool", "bad_json", "invalid_arguments"]


def bad(kind: str = "invalid_arguments") -> ToolResult:
    return ToolResult("call-1", False, "a : wrong", kind)


def good() -> ToolResult:
    return ToolResult("call-1", True, "3", None)


def execution_error() -> ToolResult:
    return ToolResult("call-1", False, "ValueError: x", "execution_error")


@pytest.mark.parametrize("kind", BAD_KINDS)
def test_bad_call_is_counted_and_asks_for_a_correction(kind: str) -> None:
    tracker = RepairTracker()

    result = tracker.record(bad(kind))

    assert result == ToolResult(
        "call-1", False, "a : wrong\nSend the corrected call.", kind
    )
    assert (tracker.bad_calls, tracker.streak) == (1, 1)


def test_original_result_is_not_modified() -> None:
    original = bad()

    RepairTracker().record(original)

    assert original.content == "a : wrong"


def test_call_past_the_limit_is_told_to_stop() -> None:
    tracker = RepairTracker(max_attempts=2)

    for _ in range(2):
        assert tracker.record(bad()).content.endswith("Send the corrected call.")
        assert tracker.exhausted is False

    assert tracker.record(bad()).content.endswith("Do not try again.")
    assert tracker.exhausted is True
    assert (tracker.bad_calls, tracker.failed) == (3, 1)


def test_zero_attempts_stops_at_the_first_bad_call() -> None:
    tracker = RepairTracker(max_attempts=0)

    assert tracker.record(bad()).content.endswith("Do not try again.")
    assert tracker.exhausted is True


@pytest.mark.parametrize("make_result", [good, execution_error])
def test_other_result_ends_the_streak_and_counts_a_repair(make_result) -> None:  # type: ignore[no-untyped-def]
    tracker = RepairTracker()
    tracker.record(bad())
    tracker.record(bad())
    result = make_result()

    assert tracker.record(result) is result
    assert (tracker.repaired, tracker.streak, tracker.bad_calls) == (1, 0, 2)


def test_good_call_without_a_streak_is_not_a_repair() -> None:
    tracker = RepairTracker()

    tracker.record(good())

    assert (tracker.bad_calls, tracker.repaired, tracker.failed) == (0, 0, 0)


def test_new_streak_gets_the_full_number_of_attempts() -> None:
    tracker = RepairTracker(max_attempts=1)
    tracker.record(bad())
    tracker.record(good())

    assert tracker.record(bad()).content.endswith("Send the corrected call.")
    assert tracker.exhausted is False


def test_exhausted_stays_set_after_a_good_call() -> None:
    tracker = RepairTracker(max_attempts=0)
    tracker.record(bad())
    tracker.record(good())

    assert tracker.exhausted is True
