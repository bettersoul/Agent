"""
多智能体协作（Multi-Agent）消息总线
Auto-generated module skeleton.
"""

"""多智能体协作消息总线 (Multi-Agent Message Bus), 2026-12-02."""

from __future__ import annotations

import queue
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


@dataclass
class Message:
    """总线中传递的消息单元。"""

    sender: str
    topic: str
    payload: str
    ts: float = field(default_factory=time.time)


Handler = Callable[[Message], None]


class MessageBus:
    """线程安全的多智能体消息总线，支持订阅/发布与请求-响应。"""

    def __init__(self) -> None:
        self._subs: Dict[str, List[Handler]] = {}
        self._lock = threading.RLock()
        self._history: List[Message] = []

    def subscribe(self, topic: str, handler: Handler) -> None:
        """注册某主题的处理回调。"""
        with self._lock:
            self._subs.setdefault(topic, []).append(handler)

    def publish(self, msg: Message) -> int:
        """发布消息，返回分发给的订阅者数量。"""
        with self._lock:
            self._history.append(msg)
            handlers = list(self._subs.get(msg.topic, []))
        for h in handlers:
            h(msg)
        return len(handlers)

    def send(self, sender: str, topic: str, payload: str) -> int:
        """便捷发布接口。"""
        return self.publish(Message(sender=sender, topic=topic, payload=payload))

    def history(self, topic: Optional[str] = None) -> List[Message]:
        """返回历史消息，可按主题过滤。"""
        with self._lock:
            return [m for m in self._history if topic is None or m.topic == topic]


class Agent:
    """运行在独立线程中的智能体，从其收件箱消费消息并回复。"""

    def __init__(self, name: str, bus: MessageBus) -> None:
        self.name = name
        self.bus = bus
        self.inbox: "queue.Queue[Message]" = queue.Queue()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self, topic: str) -> None:
        """订阅主题并启动消费线程。"""
        self.bus.subscribe(topic, self.inbox.put)
        self._thread.start()

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                msg = self.inbox.get(timeout=0.1)
            except queue.Empty:
                continue
            print(f"[{self.name}] 收到 {msg.sender}: {msg.payload}")
            if msg.topic == "task" and msg.sender != self.name:
                self.bus.send(self.name, "result", f"{self.name} 完成 {msg.payload}")

    def stop(self) -> None:
        """停止消费线程。"""
        self._stop.set()
        self._thread.join(timeout=1.0)


if __name__ == "__main__":
    bus = MessageBus()
    planner = Agent("planner", bus)
    worker = Agent("worker", bus)
    worker.start("task")
    planner.start("result")

    n = bus.send("planner", "task", "解析数据")
    print(f"任务分发给 {n} 个订阅者")
    time.sleep(0.3)
    print("历史结果:", [m.payload for m in bus.history("result")])

    planner.stop()
    worker.stop()
