"""Task — minimal-overhead unit of work."""

from __future__ import annotations

import enum
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable


class TaskStatus(enum.Enum):
    """Lifecycle states for a task."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class TaskResult:
    """Outcome of a task execution."""

    status: TaskStatus
    output: dict[str, Any] = field(default_factory=dict)
    duration_s: float = 0.0
    error: str | None = None


@dataclass
class Task:
    """A unit of work that wraps a callable and tracks its lifecycle.

    Parameters
    ----------
    name : str
        Human-readable task name.
    fn : Callable[[dict], dict] | None
        The work function. Receives a context dict, returns a result dict.
    payload : dict[str, Any]
        Data passed into *fn*.
    priority : int
        Higher values are scheduled first (default 0).
    tags : list[str]
        Free-form tags for filtering / routing.
    id : str
        Unique identifier (auto-generated).
    """

    name: str
    fn: Callable[[dict], dict] | None = None
    payload: dict[str, Any] = field(default_factory=dict)
    priority: int = 0
    tags: list[str] = field(default_factory=list)
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])

    # Internal state --------------------------------------------------
    _status: TaskStatus = field(default=TaskStatus.PENDING, init=False, repr=False)
    _result: TaskResult | None = field(default=None, init=False, repr=False)

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def status(self) -> TaskStatus:
        return self._status

    @property
    def result(self) -> TaskResult | None:
        return self._result

    # ------------------------------------------------------------------
    # Execution
    # ------------------------------------------------------------------

    def execute(self, context: dict[str, Any] | None = None) -> TaskResult:
        """Run the task's *fn*, measure duration, and return a TaskResult."""
        if self._status == TaskStatus.CANCELLED:
            self._result = TaskResult(status=TaskStatus.CANCELLED)
            return self._result

        if self.fn is None:
            self._status = TaskStatus.FAILED
            self._result = TaskResult(status=TaskStatus.FAILED, error="No function defined")
            return self._result

        self._status = TaskStatus.RUNNING
        start = time.monotonic()
        try:
            merged = {**(context or {}), **self.payload}
            output = self.fn(merged)
            self._status = TaskStatus.COMPLETED
            self._result = TaskResult(
                status=TaskStatus.COMPLETED,
                output=output if isinstance(output, dict) else {"value": output},
                duration_s=time.monotonic() - start,
            )
        except Exception as exc:
            self._status = TaskStatus.FAILED
            self._result = TaskResult(
                status=TaskStatus.FAILED,
                error=str(exc),
                duration_s=time.monotonic() - start,
            )
        return self._result

    def cancel(self) -> None:
        """Mark the task as cancelled."""
        self._status = TaskStatus.CANCELLED
        self._result = TaskResult(status=TaskStatus.CANCELLED)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def __repr__(self) -> str:
        return f"Task(name={self.name!r}, id={self.id!r}, status={self._status.value}, priority={self.priority})"
