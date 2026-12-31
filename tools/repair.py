from dataclasses import replace

from tools.validate import ToolResult


class RepairTracker:
    """Counts bad tool calls and tells the model whether to try again.

    A bad call is one rejected before the tool ran: an unknown tool, bad JSON
    or invalid arguments. Consecutive bad calls form a streak, which any other
    result ends.

    Attributes:
        bad_calls: Total bad calls seen.
        repaired: Streaks that were followed by a result that was not bad.
        failed: Bad calls made after the allowed attempts ran out.
        streak: Bad calls in a row so far.
        exhausted: True once a streak has gone past ``max_attempts``. It is
            not reset.
        max_attempts: Bad calls in a row that may still be corrected.
    """

    def __init__(self, max_attempts: int = 2) -> None:
        """Start with all counts at zero.

        Args:
            max_attempts: Bad calls in a row that may still be corrected.
        """
        self.bad_calls = 0
        self.repaired = 0
        self.failed = 0
        self.streak = 0
        self.exhausted = False
        self.max_attempts = max_attempts

    def record(self, result: ToolResult) -> ToolResult:
        """Count a tool result and add retry advice if the call was bad.

        Args:
            result: The result of one tool call.

        Returns:
            For a bad call, a copy of ``result`` whose content ends with
            "Send the corrected call." or, past the limit, "Do not try again."
            Any other result is returned unchanged.
        """
        if result.error_kind in ["unknown_tool", "bad_json", "invalid_arguments"]:
            self.bad_calls = self.bad_calls + 1
            self.streak = self.streak + 1

            if self.streak <= self.max_attempts:
                temp_result = replace(
                    result, content=result.content + "\n" + "Send the corrected call."
                )

            else:
                self.failed = self.failed + 1
                self.exhausted = True
                temp_result = replace(
                    result, content=result.content + "\n" + "Do not try again."
                )

            return temp_result

        if self.streak > 0:
            self.repaired = self.repaired + 1
            self.streak = 0

        return result
