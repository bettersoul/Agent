"""
多智能体协作（Multi-Agent）消息总线
Auto-generated module skeleton.
"""

"""多智能体协作消息总线模块 (2026-12-01)。"""
from __future__ import annotations

import queue
import threading
from typing import Callable, Dict, List, Optional, Set


class MessageBus:
    """多智能体消息总线：支持订阅、广播、点对点投递与后台分发线程。

    每个智能体通过 register() 注册一个 handler，总线将消息投递到对应
    收件箱队列，由独立分发线程异步调用 handler，避免智能体之间耦合。
    """

    def __init__(self) -> None:
        self._handlers: Dict[str, Callable[[str, str], None]] = {}
        self._inbox: "queue.Queue[Optional[tuple[str, str, str]]]" = queue.Queue()
        self._lock = threading.Lock()
        self._running = False
        self._worker: Optional[threading.Thread] = None
        self._history: List[tuple[str, str, str]] = []

    def register(self, agent_id: str, handler: Callable[[str, str], None]) -> None:
        """注册智能体及其消息处理函数（签名: handler(sender, payload)）。"""
        with self._lock:
            self._handlers[agent_id] = handler

    def unregister(self, agent_id: str) -> None:
        """注销智能体。"""
        with self._lock:
            self._handlers.pop(agent_id, None)

    def send(self, sender: str, recipient: str, payload: str) -> None:
        """向指定智能体投递消息。"""
        self._inbox.put((sender, recipient, payload))

    def broadcast(self, sender: str, payload: str, exclude: Set[str] | None = None) -> None:
        """向所有已注册智能体广播消息，可排除部分接收者。"""
        exclude = exclude or set()
        with self._lock:
            targets = [a for a in self._handlers if a != sender and a not in exclude]
        for target in targets:
            self._inbox.put((sender, target, payload))

    def _dispatch_loop(self) -> None:
        """后台线程：持续从收件箱取出消息并分发给对应 handler。"""
        while self._running:
            try:
                item = self._inbox.get(timeout=0.1)
            except queue.Empty:
                continue
            if item is None:
                break
            sender, recipient, payload = item
            with self._lock:
                handler = self._handlers.get(recipient)
            if handler is not None:
                self._history.append(item)
                try:
                    handler(sender, payload)
                except Exception as exc:  # 单个智能体异常不影响总线
                    print(f"[bus] handler for {recipient} failed: {exc}")

    def start(self) -> None:
        """启动分发线程。"""
        if self._running:
            return
        self._running = True
        self._worker = threading.Thread(target=self._dispatch_loop, daemon=True)
        self._worker.start()

    def stop(self) -> None:
        """停止分发线程并等待其退出。"""
        if not self._running:
            return
        self._running = False
        self._inbox.put(None)
        if self._worker is not None:
            self._worker.join(timeout=1.0)
        self._worker = None

    def history(self) -> List[tuple[str, str, str]]:
        """返回已分发消息记录 (sender, recipient, payload)。"""
        return list(self._history)


if __name__ == '__main__':
    bus = MessageBus()
    bus.register("planner", lambda s, p: print(f"planner <- {s}: {p}"))
    bus.register("executor", lambda s, p: print(f"executor <- {s}: {p}"))
    bus.register("critic", lambda s, p: print(f"critic <- {s}: {p}"))

    bus.start()
    bus.broadcast("planner", "任务已拆解：抓取 -> 分析 -> 报告")
    bus.send("executor", "critic", "分析结果待评审")
    bus.send("critic", "planner", "评审通过，进入报告阶段")
    bus.stop()

    print(f"共分发 {len(bus.history())} 条消息")
