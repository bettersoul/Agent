"""
多智能体协作（Multi-Agent）消息总线
Auto-generated module skeleton.
"""

"""多智能体协作消息总线 (Multi-Agent Message Bus) — 2026-12-02."""
from __future__ import annotations

import queue
import threading
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


@dataclass
class Message:
    """智能体之间传递的消息。"""
    sender: str
    topic: str
    payload: object
    seq: int = 0


class MessageBus:
    """线程安全的多智能体消息总线，支持主题订阅与广播。"""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._handlers: Dict[str, List[Callable[[Message], None]]] = {}
        self._history: List[Message] = []
        self._seq = 0

    def subscribe(self, topic: str, handler: Callable[[Message], None]) -> None:
        """订阅指定主题，支持通配符 '*' 接收所有消息。"""
        with self._lock:
            self._handlers.setdefault(topic, []).append(handler)

    def publish(self, sender: str, topic: str, payload: object) -> Message:
        """发布消息并同步分发给所有订阅者（含通配符订阅者）。"""
        with self._lock:
            self._seq += 1
            msg = Message(sender=sender, topic=topic, payload=payload, seq=self._seq)
            self._history.append(msg)
            targets = list(self._handlers.get(topic, [])) + list(self._handlers.get("*", []))
        for handler in targets:
            try:
                handler(msg)
            except Exception as exc:  # 单个处理器失败不影响其他处理器
                print(f"[bus] handler error for {topic}: {exc}")
        return msg

    def history(self, topic: Optional[str] = None) -> List[Message]:
        """返回消息历史，可按主题过滤。"""
        with self._lock:
            if topic is None:
                return list(self._history)
            return [m for m in self._history if m.topic == topic]


class Agent:
    """示例智能体：拥有独立的收件队列并能向总线广播。"""

    def __init__(self, name: str, bus: MessageBus) -> None:
        self.name = name
        self.bus = bus
        self.inbox: "queue.Queue[Message]" = queue.Queue()
        bus.subscribe("*", self._receive)

    def _receive(self, msg: Message) -> None:
        if msg.sender != self.name:
            self.inbox.put(msg)

    def send(self, topic: str, payload: object) -> None:
        """向总线发送消息。"""
        self.bus.publish(self.name, topic, payload)

    def drain(self) -> List[Message]:
        """取出并返回当前收件箱中的所有消息。"""
        items: List[Message] = []
        while not self.inbox.empty():
            items.append(self.inbox.get_nowait())
        return items


if __name__ == "__main__":
    bus = MessageBus()
    planner = Agent("planner", bus)
    worker = Agent("worker", bus)

    worker.send("task.done", {"task": "build", "status": "ok"})
    planner.send("plan.created", ["step1", "step2"])

    for msg in planner.drain():
        print(f"{planner.name} <- {msg.sender}: {msg.topic} {msg.payload}")
    for msg in worker.drain():
        print(f"{worker.name} <- {msg.sender}: {msg.topic} {msg.payload}")
    print("history:", [(m.seq, m.topic) for m in bus.history()])
