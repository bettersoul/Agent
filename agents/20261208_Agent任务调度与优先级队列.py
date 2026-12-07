"""
Agent 任务调度与优先级队列
Auto-generated module skeleton.
"""

"""Agent 任务调度与优先级队列模块。日期标记：2026-12-08。"""
from __future__ import annotations

import heapq
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass(order=True)
class Task:
    """带优先级的 Agent 任务，数值越小优先级越高。"""
    priority: int
    task_id: str = field(compare=False)
    action: Callable[[], Any] = field(compare=False)
    created_at: float = field(default_factory=time.time, compare=False)
    tags: Dict[str, Any] = field(default_factory=dict, compare=False)


class TaskScheduler:
    """基于最小堆的 Agent 任务调度器，支持入队、出队与批量执行。"""

    def __init__(self) -> None:
        self._heap: List[Task] = []
        self._cancelled: set[str] = set()

    def submit(self, task: Task) -> None:
        """提交任务到优先级队列。"""
        heapq.heappush(self._heap, task)

    def cancel(self, task_id: str) -> bool:
        """惰性取消任务，存在则标记并返回 True。"""
        if any(t.task_id == task_id for t in self._heap):
            self._cancelled.add(task_id)
            return True
        return False

    def pop(self) -> Optional[Task]:
        """弹出最高优先级且未被取消的任务。"""
        while self._heap:
            task = heapq.heappop(self._heap)
            if task.task_id not in self._cancelled:
                return task
            self._cancelled.discard(task.task_id)
        return None

    def run_all(self) -> List[Any]:
        """按优先级依次执行所有任务并返回结果列表。"""
        results: List[Any] = []
        while (task := self.pop()) is not None:
            results.append(task.action())
        return results

    def __len__(self) -> int:
        return len(self._heap) - len(self._cancelled)


if __name__ == '__main__':
    sched = TaskScheduler()
    sched.submit(Task(priority=5, task_id='low', action=lambda: 'low done'))
    sched.submit(Task(priority=1, task_id='high', action=lambda: 'high done'))
    sched.submit(Task(priority=3, task_id='mid', action=lambda: 'mid done'))
    sched.cancel('mid')
    print('pending:', len(sched))
    for r in sched.run_all():
        print(r)
