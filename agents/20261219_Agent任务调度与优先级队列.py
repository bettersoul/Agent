"""
Agent 任务调度与优先级队列
Auto-generated module skeleton.
"""

"""Agent 任务调度与优先级队列模块（2026-12-19）。"""

from __future__ import annotations

import heapq
import itertools
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass(order=True)
class Task:
    """带优先级的 Agent 任务，priority 越小越先执行。"""

    priority: int
    seq: int = field(compare=True)
    name: str = field(compare=False, default="")
    payload: Any = field(compare=False, default=None)
    handler: Optional[Callable[[Any], Any]] = field(compare=False, default=None)


class TaskScheduler:
    """基于堆的优先级任务调度器，支持入队、出队与批量执行。"""

    def __init__(self) -> None:
        self._heap: List[Task] = []
        self._counter = itertools.count()
        self._seen: Dict[str, int] = {}

    def submit(self, name: str, priority: int = 5, payload: Any = None,
               handler: Optional[Callable[[Any], Any]] = None) -> Task:
        """提交任务；同名任务以更高优先级（数值更小）覆盖旧调度。"""
        if name in self._seen and self._seen[name] <= priority:
            return Task(priority, next(self._counter), name, payload, handler)
        self._seen[name] = priority
        task = Task(priority, next(self._counter), name, payload, handler)
        heapq.heappush(self._heap, task)
        return task

    def pop(self) -> Optional[Task]:
        """取出当前最高优先级任务，忽略已被覆盖的过期条目。"""
        while self._heap:
            task = heapq.heappop(self._heap)
            if self._seen.get(task.name) == task.priority:
                return task
        return None

    def run_all(self) -> List[Any]:
        """按优先级依次执行全部任务并返回结果列表。"""
        results: List[Any] = []
        while (task := self.pop()) is not None:
            handler = task.handler or (lambda p: p)
            results.append(handler(task.payload))
        return results

    def __len__(self) -> int:
        return len(self._heap)


if __name__ == "__main__":
    scheduler = TaskScheduler()
    scheduler.submit("plan", priority=2, payload="q3", handler=str.upper)
    scheduler.submit("fetch", priority=1, payload="data", handler=str.strip)
    scheduler.submit("report", priority=3, payload=[1, 2], handler=sum)
    for task in scheduler.run_all():
        print(f"done -> {task}")
    print("remaining:", len(scheduler))
