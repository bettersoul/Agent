"""
Agent 任务调度与优先级队列
Auto-generated module skeleton.
"""

"""Agent 任务调度与优先级队列。日期: 2026-12-04"""
from __future__ import annotations

import heapq
import itertools
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass(order=True)
class Task:
    """Agent 任务，按优先级(数值越小越优先)与入队顺序排序。"""
    priority: int
    seq: int
    name: str = field(compare=False)
    fn: Callable[[], Any] = field(compare=False)
    max_retries: int = field(default=0, compare=False)
    result: Any = field(default=None, compare=False)
    attempts: int = field(default=0, compare=False)


class TaskScheduler:
    """优先级任务调度器：提交、弹出最高优先级任务并执行，支持失败重试。"""

    def __init__(self) -> None:
        self._heap: List[Task] = []
        self._counter = itertools.count()
        self._done: Dict[str, Any] = {}

    def submit(self, name: str, fn: Callable[[], Any], priority: int = 5,
               max_retries: int = 0) -> Task:
        """提交任务，priority 越小越优先。"""
        task = Task(priority, next(self._counter), name, fn, max_retries)
        heapq.heappush(self._heap, task)
        return task

    def pop(self) -> Optional[Task]:
        """弹出优先级最高的任务，队列为空返回 None。"""
        return heapq.heappop(self._heap) if self._heap else None

    def run_next(self) -> Optional[Task]:
        """执行一个任务；失败则按重试策略重新入队（优先级后延 1）。"""
        task = self.pop()
        if task is None:
            return None
        task.attempts += 1
        try:
            task.result = task.fn()
            self._done[task.name] = task.result
        except Exception as exc:  # noqa: BLE001
            if task.attempts <= task.max_retries:
                task.priority += 1
                heapq.heappush(self._heap, Task(
                    task.priority, task.seq, task.name, task.fn,
                    task.max_retries, task.result, task.attempts))
            else:
                self._done[task.name] = f"FAILED: {exc}"
        return task

    def run_all(self, limit: int = 100) -> Dict[str, Any]:
        """在有限步数内清空队列并返回结果映射。"""
        for _ in range(limit):
            if self.run_next() is None:
                break
        return dict(self._done)

    def __len__(self) -> int:
        return len(self._heap)


if __name__ == '__main__':
    sched = TaskScheduler()
    flaky = {'n': 0}

    def unstable() -> str:
        flaky['n'] += 1
        if flaky['n'] < 3:
            raise RuntimeError("temporary failure")
        return "recovered"

    sched.submit("low", lambda: "low-done", priority=9)
    sched.submit("high", lambda: "high-done", priority=1)
    sched.submit("flaky", unstable, priority=3, max_retries=3)

    while len(sched):
        t = sched.run_next()
        print(f"ran {t.name} (attempt {t.attempts}) priority={t.priority}")
        time.sleep(0.01)

    print("results:", sched.run_all())
