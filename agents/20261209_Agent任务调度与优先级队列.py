"""
Agent 任务调度与优先级队列
Auto-generated module skeleton.
"""

"""Agent 任务调度与优先级队列模块（2026-12-09）。"""
from __future__ import annotations

import heapq
import itertools
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


@dataclass(order=True)
class Task:
    """待调度任务：优先级数值越小越先执行，同优先级按入队顺序。"""
    priority: int
    seq: int
    name: str = field(compare=False)
    fn: Callable[[], object] = field(compare=False, default=lambda: None)
    created_at: float = field(compare=False, default_factory=time.time)


class Scheduler:
    """基于优先级堆的 Agent 任务调度器，支持入队、出队与批量执行。"""

    def __init__(self) -> None:
        self._heap: List[Task] = []
        self._counter = itertools.count()
        self._results: Dict[str, object] = {}

    def submit(self, name: str, fn: Callable[[], object], priority: int = 5) -> Task:
        """提交任务，priority 越小越先执行。"""
        task = Task(priority, next(self._counter), name, fn)
        heapq.heappush(self._heap, task)
        return task

    def pop(self) -> Optional[Task]:
        """取出最高优先级任务，队列为空时返回 None。"""
        return heapq.heappop(self._heap) if self._heap else None

    def run_all(self) -> Dict[str, object]:
        """按优先级依次执行全部任务，返回 {任务名: 结果}。"""
        while self._heap:
            task = self.pop()
            assert task is not None
            try:
                self._results[task.name] = task.fn()
            except Exception as exc:  # 单个任务失败不影响后续调度
                self._results[task.name] = exc
        return self._results

    def __len__(self) -> int:
        return len(self._heap)


if __name__ == '__main__':
    scheduler = Scheduler()
    scheduler.submit("low", lambda: "low done", priority=9)
    scheduler.submit("high", lambda: "high done", priority=1)
    scheduler.submit("mid", lambda: "mid done", priority=5)
    scheduler.submit("boom", lambda: 1 / 0, priority=3)
    print("队列长度:", len(scheduler))
    print("首个任务:", scheduler.pop().name)  # high
    for name, result in scheduler.run_all().items():
        print(f"{name}: {result!r}")
