"""
多智能体协作（Multi-Agent）消息总线
Auto-generated module skeleton.
"""

"""Multi-Agent message bus module (2026-12-19)."""
from __future__ import annotations

import queue
import threading
import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class Message:
    """A single message routed through the bus."""
    sender: str
    topic: str
    payload: Any
    msg_id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    reply_to: Optional[str] = None


class MessageBus:
    """Thread-safe publish/subscribe bus for multi-agent collaboration.

    Agents register handlers on topics; messages are delivered asynchronously
    to every subscriber of the topic. Supports request/reply via reply_to.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._subs: Dict[str, List[Callable[[Message], None]]] = defaultdict(list)
        self._queues: Dict[str, "queue.Queue[Message]"] = {}
        self._workers: Dict[str, threading.Thread] = {}
        self._running = True

    def subscribe(self, agent: str, topic: str, handler: Callable[[Message], None]) -> None:
        """Register a handler for an agent on a topic."""
        with self._lock:
            self._subs[topic].append(handler)
            if agent not in self._queues:
                q: "queue.Queue[Message]" = queue.Queue()
                self._queues[agent] = q
                t = threading.Thread(target=self._loop, args=(agent, q), daemon=True)
                self._workers[agent] = t
                t.start()

    def publish(self, sender: str, topic: str, payload: Any, reply_to: Optional[str] = None) -> Message:
        """Publish a message to all subscribers of the topic."""
        msg = Message(sender=sender, topic=topic, payload=payload, reply_to=reply_to)
        with self._lock:
            handlers = list(self._subs.get(topic, []))
        for h in handlers:
            h(msg)
        return msg

    def send(self, sender: str, target: str, payload: Any) -> None:
        """Enqueue a direct message to a specific agent's queue."""
        with self._lock:
            q = self._queues.get(target)
        if q is None:
            raise KeyError(f"unknown agent: {target}")
        q.put(Message(sender=sender, topic="direct", payload=payload))

    def _loop(self, agent: str, q: "queue.Queue[Message]") -> None:
        while self._running:
            try:
                msg = q.get(timeout=0.1)
            except queue.Empty:
                continue
            with self._lock:
                handlers = list(self._subs.get(msg.topic, []))
            for h in handlers:
                h(msg)

    def shutdown(self) -> None:
        """Stop all worker threads."""
        self._running = False
        for t in self._workers.values():
            t.join(timeout=0.5)


if __name__ == "__main__":
    bus = MessageBus()
    log: List[str] = []

    def on_task(msg: Message) -> None:
        log.append(f"{msg.sender}->{msg.topic}: {msg.payload}")
        if msg.reply_to:
            bus.send(msg.sender, "planner", f"done:{msg.payload}")

    bus.subscribe("worker", "task", on_task)
    bus.subscribe("planner", "direct", lambda m: log.append(f"direct:{m.payload}"))
    bus.publish("planner", "task", "analyze-data", reply_to="planner")
    bus.publish("planner", "task", "write-report")
    import time; time.sleep(0.2)
    bus.shutdown()
    print("\n".join(log))
