"""EventBus — lightweight pub/sub for inter-agent communication."""

from __future__ import annotations

import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class Event:
    """A single event on the bus."""

    topic: str
    payload: dict[str, Any] = field(default_factory=dict)
    sender: str | None = None
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:10])


# Type alias for handler callables
Handler = Callable[[Event], None]


@dataclass
class EventBus:
    """Simple in-process pub/sub event bus.

    Agents (or any code) can subscribe to topics and publish events.
    All dispatch is synchronous and immediate.
    """

    _subscriptions: dict[str, list[Handler]] = field(
        default_factory=lambda: defaultdict(list), repr=False, init=False,
    )
    _history: list[Event] = field(default_factory=list, repr=False, init=False)

    # ------------------------------------------------------------------
    # Subscribe / unsubscribe
    # ------------------------------------------------------------------

    def subscribe(self, topic: str, handler: Handler) -> None:
        """Register *handler* for *topic*."""
        self._subscriptions[topic].append(handler)

    def unsubscribe(self, topic: str, handler: Handler) -> bool:
        """Remove *handler* from *topic*. Returns True if removed."""
        handlers = self._subscriptions.get(topic, [])
        try:
            handlers.remove(handler)
            return True
        except ValueError:
            return False

    # ------------------------------------------------------------------
    # Publish
    # ------------------------------------------------------------------

    def publish(self, topic: str, payload: dict[str, Any] | None = None, *, sender: str | None = None) -> Event:
        """Publish an event to all subscribers of *topic*."""
        event = Event(topic=topic, payload=payload or {}, sender=sender)
        self._history.append(event)
        for handler in list(self._subscriptions.get(topic, [])):
            handler(event)
        return event

    # ------------------------------------------------------------------
    # History / introspection
    # ------------------------------------------------------------------

    @property
    def history(self) -> list[Event]:
        """Return a shallow copy of the event history."""
        return list(self._history)

    def history_for(self, topic: str) -> list[Event]:
        """Return history filtered to *topic*."""
        return [e for e in self._history if e.topic == topic]

    def clear_history(self) -> None:
        """Wipe the event history."""
        self._history.clear()

    def subscriber_count(self, topic: str) -> int:
        return len(self._subscriptions.get(topic, []))

    def __repr__(self) -> str:
        topics = len(self._subscriptions)
        return f"EventBus(topics={topics}, events={len(self._history)})"
