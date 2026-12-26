"""
Agent 任务调度与优先级队列
Auto-generated module skeleton.
"""

"""Agent task scheduler with a priority queue. Date: 2026-12-26."""
from __future__ import annotations

import heapq
import itertools
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple


@dataclass(order=True)
class Task:
    """A schedulable agent task ordered by priority, then enqueue order."""

    priority: int = field(compare=True)
    seq: int = field(compare=True)
    name: str = field(compare=False, default="")
    payload: Any = field(compare=False, default=None)
    retries: int = field(compare=False, default=0)
    max_retries: int = field(compare=False, default=0)


class PriorityScheduler:
    """Min-heap scheduler (lower priority number = runs first) with retries."""

    def __init__(self) -> None:
        self._heap: List[Task] = []
        self._seq = itertools.count()
        self._stats: Dict[str, int] = {"enqueued": 0, "done": 0, "failed": 0, "retried": 0}

    def enqueue(self, name: str, handler: Callable[[Any], Any], priority: int = 10,
                payload: Any = None, max_retries: int = 0) -> Task:
        """Push a task into the queue and return it."""
        task = Task(priority, next(self._seq), name, (handler, payload), 0, max_retries)
        heapq.heappush(self._heap, task)
        self._stats["enqueued"] += 1
        return task

    def pop(self) -> Optional[Task]:
        """Pop the highest-priority task, or None when empty."""
        return heapq.heappop(self._heap) if self._heap else None

    def __len__(self) -> int:
        return len(self._heap)

    def run_next(self) -> Tuple[Optional[str], Any]:
        """Execute one task; on error, requeue until retries are exhausted."""
        task = self.pop()
        if task is None:
            return None, None
        handler, payload = task.payload
        try:
            result = handler(payload)
            self._stats["done"] += 1
            return task.name, result
        except Exception as exc:  # noqa: BLE001 - demo scheduler surfaces errors
            if task.retries < task.max_retries:
                task.retries += 1
                heapq.heappush(self._heap, task)
                self._stats["retried"] += 1
                return task.name, f"retry {task.retries}/{task.max_retries}: {exc}"
            self._stats["failed"] += 1
            return task.name, f"failed: {exc}"

    def drain(self) -> List[Tuple[Optional[str], Any]]:
        """Run all queued tasks until the queue is empty."""
        out: List[Tuple[Optional[str], Any]] = []
        while self._heap:
            out.append(self.run_next())
        return out

    @property
    def stats(self) -> Dict[str, int]:
        """Return a copy of execution counters."""
        return dict(self._stats)


if __name__ == "__main__":
    sched = PriorityScheduler()
    sched.enqueue("low-report", lambda p: f"report {p}", priority=50, payload="Q4")
    sched.enqueue("high-urgent", lambda p: f"alert {p}", priority=1, payload="CPU")
    sched.enqueue("flaky", lambda p: (_ for _ in ()).throw(RuntimeError("boom")),
                  priority=5, payload=None, max_retries=2)
    sched.enqueue("mid-sync", lambda p: f"sync {p}", priority=20, payload="users")
    for name, result in sched.drain():
        print(f"{time.strftime('%H:%M:%S')} {name}: {result}")
    print("stats:", sched.stats)
