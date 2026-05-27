"""AgentPool — manage a named collection of agents."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterator

from .agent import Agent


@dataclass
class AgentPool:
    """A collection of agents that can be queried by capability.

    Parameters
    ----------
    name : str
        Name for this pool (e.g. ``"negotiators"``).
    agents : list[Agent]
        Initial agents in the pool.
    """

    name: str
    agents: list[Agent] = field(default_factory=list)

    # ------------------------------------------------------------------
    # Mutations
    # ------------------------------------------------------------------

    def add(self, agent: Agent) -> None:
        """Add an agent to the pool."""
        self.agents.append(agent)

    def remove(self, agent_id: str) -> Agent | None:
        """Remove an agent by id. Returns the removed agent or None."""
        for i, a in enumerate(self.agents):
            if a.id == agent_id:
                return self.agents.pop(i)
        return None

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    def get(self, agent_id: str) -> Agent | None:
        """Look up an agent by id."""
        for a in self.agents:
            if a.id == agent_id:
                return a
        return None

    def with_capability(self, capability: str) -> list[Agent]:
        """Return all agents that advertise *capability*."""
        return [a for a in self.agents if a.can(capability)]

    @property
    def size(self) -> int:
        return len(self.agents)

    def __iter__(self) -> Iterator[Agent]:
        return iter(self.agents)

    def __len__(self) -> int:
        return self.size

    def __repr__(self) -> str:
        return f"AgentPool(name={self.name!r}, size={self.size})"
