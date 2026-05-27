"""Comprehensive test suite for cacapn."""

from __future__ import annotations

import pytest

from cacapn import Agent, AgentPool, EventBus, Runner, Task, TaskResult, TaskStatus
from cacapn.event import Event


# =====================================================================
# Agent tests
# =====================================================================


class TestAgent:
    def test_creation_defaults(self):
        a = Agent(name="alpha")
        assert a.name == "alpha"
        assert a.capabilities == []
        assert a.behavior is None
        assert a.metadata == {}
        assert len(a.id) == 12

    def test_unique_ids(self):
        ids = {Agent(name="a").id for _ in range(100)}
        assert len(ids) == 100

    def test_can(self):
        a = Agent(name="a", capabilities=["negotiate", "analyze"])
        assert a.can("negotiate")
        assert not a.can("fly")

    def test_act_with_behavior(self):
        a = Agent(name="echo", behavior=lambda p: {"echo": p})
        result = a.act({"msg": "hi"})
        assert result == {"echo": {"msg": "hi"}}

    def test_act_no_behavior(self):
        a = Agent(name="empty")
        result = a.act()
        assert "error" in result

    def test_act_empty_payload(self):
        a = Agent(name="unit", behavior=lambda p: {"received": p})
        result = a.act()
        assert result == {"received": {}}

    def test_repr(self):
        a = Agent(name="bot", capabilities=["x"])
        r = repr(a)
        assert "bot" in r and "x" in r

    def test_equality_and_hash(self):
        a = Agent(name="a")
        b = Agent(name="a")
        assert a != b  # different ids
        assert a == a
        assert hash(a) != hash(b)

    def test_custom_id(self):
        a = Agent(name="a", id="fixed1234567")
        assert a.id == "fixed1234567"


# =====================================================================
# Task tests
# =====================================================================


class TestTask:
    def test_creation_defaults(self):
        t = Task(name="t1")
        assert t.name == "t1"
        assert t.status == TaskStatus.PENDING
        assert t.result is None
        assert t.priority == 0

    def test_execute_success(self):
        t = Task(name="add", fn=lambda c: {"sum": c.get("a", 0) + c.get("b", 0)}, payload={"a": 2, "b": 3})
        r = t.execute()
        assert r.status == TaskStatus.COMPLETED
        assert r.output == {"sum": 5}
        assert r.error is None
        assert r.duration_s >= 0

    def test_execute_failure(self):
        def boom(_):
            raise ValueError("kaboom")

        t = Task(name="boom", fn=boom)
        r = t.execute()
        assert r.status == TaskStatus.FAILED
        assert "kaboom" in (r.error or "")

    def test_execute_no_fn(self):
        t = Task(name="empty")
        r = t.execute()
        assert r.status == TaskStatus.FAILED
        assert r.error is not None

    def test_cancel(self):
        t = Task(name="cancellable", fn=lambda _: {})
        t.cancel()
        assert t.status == TaskStatus.CANCELLED
        r = t.execute()
        assert r.status == TaskStatus.CANCELLED

    def test_context_merge(self):
        t = Task(name="ctx", fn=lambda c: {"x": c["x"]}, payload={"x": 42})
        r = t.execute(context={"y": 1})
        assert r.output == {"x": 42}

    def test_non_dict_return_wrapped(self):
        t = Task(name="val", fn=lambda _: "hello")
        r = t.execute()
        assert r.output == {"value": "hello"}

    def test_priority_ordering(self):
        t1 = Task(name="low", priority=1)
        t2 = Task(name="high", priority=10)
        assert sorted([t1, t2], key=lambda t: t.priority, reverse=True) == [t2, t1]


# =====================================================================
# AgentPool tests
# =====================================================================


class TestAgentPool:
    def test_add_and_size(self):
        pool = AgentPool(name="test")
        pool.add(Agent(name="a"))
        pool.add(Agent(name="b"))
        assert pool.size == 2
        assert len(pool) == 2

    def test_remove(self):
        a = Agent(name="a")
        pool = AgentPool(name="test", agents=[a])
        removed = pool.remove(a.id)
        assert removed is a
        assert pool.size == 0

    def test_remove_missing(self):
        pool = AgentPool(name="test")
        assert pool.remove("nope") is None

    def test_get(self):
        a = Agent(name="a")
        pool = AgentPool(name="test", agents=[a])
        assert pool.get(a.id) is a
        assert pool.get("nope") is None

    def test_with_capability(self):
        a1 = Agent(name="a1", capabilities=["negotiate"])
        a2 = Agent(name="a2", capabilities=["analyze"])
        a3 = Agent(name="a3", capabilities=["negotiate", "analyze"])
        pool = AgentPool(name="test", agents=[a1, a2, a3])
        neg = pool.with_capability("negotiate")
        assert len(neg) == 2
        assert a1 in neg and a3 in neg

    def test_iteration(self):
        agents = [Agent(name=str(i)) for i in range(3)]
        pool = AgentPool(name="test", agents=agents)
        assert list(pool) == agents

    def test_repr(self):
        pool = AgentPool(name="p", agents=[Agent(name="a")])
        assert "p" in repr(pool)


# =====================================================================
# EventBus tests
# =====================================================================


class TestEventBus:
    def test_subscribe_and_publish(self):
        bus = EventBus()
        received: list[Event] = []
        bus.subscribe("topic", received.append)
        event = bus.publish("topic", {"key": "val"})
        assert len(received) == 1
        assert received[0].topic == "topic"
        assert received[0].payload == {"key": "val"}

    def test_multiple_subscribers(self):
        bus = EventBus()
        r1: list[Event] = []
        r2: list[Event] = []
        bus.subscribe("t", r1.append)
        bus.subscribe("t", r2.append)
        bus.publish("t")
        assert len(r1) == 1 and len(r2) == 1

    def test_unsubscribe(self):
        bus = EventBus()
        handler = lambda e: None
        bus.subscribe("t", handler)
        assert bus.subscriber_count("t") == 1
        assert bus.unsubscribe("t", handler) is True
        assert bus.subscriber_count("t") == 0
        assert bus.unsubscribe("t", handler) is False

    def test_no_subscriber_no_error(self):
        bus = EventBus()
        bus.publish("unknown")  # should not raise

    def test_history(self):
        bus = EventBus()
        bus.publish("a", {"i": 1})
        bus.publish("b", {"i": 2})
        assert len(bus.history) == 2
        assert bus.history_for("a") == [bus.history[0]]

    def test_clear_history(self):
        bus = EventBus()
        bus.publish("x")
        bus.clear_history()
        assert len(bus.history) == 0

    def test_sender(self):
        bus = EventBus()
        e = bus.publish("t", sender="agent-1")
        assert e.sender == "agent-1"


# =====================================================================
# Runner tests
# =====================================================================


class TestRunner:
    def test_basic_run(self):
        tasks = [
            Task(name="t1", fn=lambda c: {"v": 1}),
            Task(name="t2", fn=lambda c: {"v": 2}),
        ]
        runner = Runner()
        report = runner.run(tasks)
        assert report.total == 2
        assert report.completed == 2
        assert report.failed == 0
        assert report.duration_s >= 0

    def test_priority_order(self):
        order: list[str] = []
        tasks = [
            Task(name="low", priority=1, fn=lambda c: (order.append("low"), {})[1]),
            Task(name="high", priority=10, fn=lambda c: (order.append("high"), {})[1]),
        ]
        Runner().run(tasks)
        assert order == ["high", "low"]

    def test_fail_fast(self):
        tasks = [
            Task(name="fail", fn=lambda _: (_ for _ in ()).throw(RuntimeError("nope")), priority=10),
            Task(name="ok", fn=lambda _: {"ok": True}, priority=1),
        ]
        runner = Runner(fail_fast=True)
        report = runner.run(tasks)
        assert report.failed >= 1
        # Second task should not have been executed
        assert tasks[1].status == TaskStatus.PENDING

    def test_cancelled_tasks(self):
        t = Task(name="cancelled", fn=lambda _: {})
        t.cancel()
        report = Runner().run([t])
        assert report.cancelled == 1

    def test_run_single(self):
        t = Task(name="solo", fn=lambda c: {"got": c["x"]}, payload={"x": 99})
        r = Runner.run_single(t)
        assert r.status == TaskStatus.COMPLETED
        assert r.output == {"got": 99}

    def test_context_shared(self):
        results: list[dict] = []
        tasks = [
            Task(name="a", fn=lambda c: (results.append({"ctx": c.get("shared")}), {})[1]),
            Task(name="b", fn=lambda c: (results.append({"ctx": c.get("shared")}), {})[1]),
        ]
        Runner(context={"shared": "yes"}).run(tasks)
        assert all(r["ctx"] == "yes" for r in results)

    def test_repr(self):
        r = Runner(context={"k": "v"})
        assert "k" in repr(r)


# =====================================================================
# Integration
# =====================================================================


class TestIntegration:
    def test_agents_pool_runner(self):
        """End-to-end: agents act via tasks, coordinated by a pool."""
        bus = EventBus()
        received: list[Event] = []
        bus.subscribe("result", received.append)

        def make_behavior(agent_name: str):
            def behavior(payload: dict) -> dict:
                bus.publish("result", {"agent": agent_name, "out": payload.get("x", 0) * 2}, sender=agent_name)
                return {"doubled": payload.get("x", 0) * 2}
            return behavior

        a1 = Agent(name="doubler-1", capabilities=["math"], behavior=make_behavior("doubler-1"))
        a2 = Agent(name="doubler-2", capabilities=["math"], behavior=make_behavior("doubler-2"))

        pool = AgentPool(name="doubles", agents=[a1, a2])
        assert pool.size == 2

        tasks = [
            Task(name=f"task-{a.name}", fn=lambda c, a=a: a.act(c), payload={"x": 5})
            for a in pool
        ]
        report = Runner().run(tasks)
        assert report.completed == 2
        assert len(received) == 2
