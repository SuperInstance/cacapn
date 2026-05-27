"""Cacapn — Causal Chain Analysis for Agent Protocol Negotiation.

A lightweight agent framework for analyzing causal chains in agent
interactions to optimize protocol negotiation and reduce communication
overhead in multi-agent systems.
"""

from __future__ import annotations

__version__ = "0.1.0"

from .agent import Agent
from .event import EventBus
from .pool import AgentPool
from .runner import Runner
from .task import Task, TaskResult, TaskStatus

__all__ = [
    "Agent",
    "AgentPool",
    "EventBus",
    "Runner",
    "Task",
    "TaskResult",
    "TaskStatus",
]
