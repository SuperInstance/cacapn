"""Agent — lightweight identity and behavior unit."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class Agent:
    """A single agent with an identity, capabilities, and a behavior function.

    Parameters
    ----------
    name : str
        Human-readable name for this agent.
    capabilities : list[str]
        Tags describing what this agent can do.
    behavior : Callable[[dict], dict] | None
        The function the agent runs when processing a payload.
        Receives a dict payload, returns a dict result.
    metadata : dict[str, Any]
        Arbitrary metadata attached to the agent.
    """

    name: str
    capabilities: list[str] = field(default_factory=list)
    behavior: Callable[[dict], dict] | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])

    # ------------------------------------------------------------------
    # Core
    # ------------------------------------------------------------------

    def can(self, capability: str) -> bool:
        """Return True if the agent advertises *capability*."""
        return capability in self.capabilities

    def act(self, payload: dict | None = None) -> dict:
        """Execute the agent's behavior with *payload*.

        Returns ``{"error": ...}`` if no behavior is configured.
        """
        if self.behavior is None:
            return {"error": f"Agent {self.name!r} has no behavior defined"}
        return self.behavior(payload or {})

    # ------------------------------------------------------------------
    # Dunder helpers
    # ------------------------------------------------------------------

    def __repr__(self) -> str:
        caps = ", ".join(self.capabilities) if self.capabilities else "none"
        return f"Agent(name={self.name!r}, id={self.id!r}, capabilities=[{caps}])"

    def __eq__(self, other: object) -> bool:
        if isinstance(other, Agent):
            return self.id == other.id
        return NotImplemented

    def __hash__(self) -> int:
        return hash(self.id)
