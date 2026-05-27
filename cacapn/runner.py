"""Runner — execute task pools with scheduling."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Sequence

from .task import Task, TaskResult, TaskStatus


@dataclass
class RunReport:
    """Summary of a runner execution."""

    total: int
    completed: int
    failed: int
    cancelled: int
    results: list[TaskResult] = field(default_factory=list)
    duration_s: float = 0.0


@dataclass
class Runner:
    """Execute a sequence of tasks respecting priority order.

    Parameters
    ----------
    context : dict[str, Any]
        Shared context dict passed into every task.
    fail_fast : bool
        If True, stop on the first failure.
    """

    context: dict[str, Any] = field(default_factory=dict)
    fail_fast: bool = False

    # ------------------------------------------------------------------
    # Execution
    # ------------------------------------------------------------------

    def run(self, tasks: Sequence[Task]) -> RunReport:
        """Execute *tasks* sorted by descending priority.

        Returns a RunReport summarising outcomes.
        """
        import time as _time

        start = _time.monotonic()
        ordered = sorted(tasks, key=lambda t: t.priority, reverse=True)
        results: list[TaskResult] = []
        completed = failed = cancelled = 0

        for task in ordered:
            if task.status == TaskStatus.CANCELLED:
                cancelled += 1
                results.append(task.result or TaskResult(status=TaskStatus.CANCELLED))
                continue

            result = task.execute(self.context)
            results.append(result)

            if result.status == TaskStatus.COMPLETED:
                completed += 1
            elif result.status == TaskStatus.FAILED:
                failed += 1
                if self.fail_fast:
                    break
            else:
                failed += 1

        duration = _time.monotonic() - start
        return RunReport(
            total=len(ordered),
            completed=completed,
            failed=failed,
            cancelled=cancelled,
            results=results,
            duration_s=duration,
        )

    # ------------------------------------------------------------------
    # Convenience
    # ------------------------------------------------------------------

    @staticmethod
    def run_single(task: Task, context: dict[str, Any] | None = None) -> TaskResult:
        """Execute a single task without constructing a Runner."""
        runner = Runner(context=context or {})
        report = runner.run([task])
        return report.results[0]

    def __repr__(self) -> str:
        return f"Runner(fail_fast={self.fail_fast}, context_keys={list(self.context.keys())})"
