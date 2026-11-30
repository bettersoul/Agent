"""
Agent 任务调度与优先级队列
Auto-generated module skeleton.
"""

"""Agent 任务调度与优先级队列模块 (2026-11-30)."""

import heapq
import itertools
import time
from dataclasses import dataclass, field


@dataclass(order=False)
class Task:
    """待调度的 Agent 任务，优先级数值越小越先执行。"""
    name: str
    priority: int
    created_at: float = field(default_factory=time.time)
    payload: str = ""


class TaskScheduler:
    """基于堆的优先级队列调度器，支持稳定排序与延迟执行。"""

    def __init__(self) -> None:
        self._heap: list[tuple[int, int, float, Task]] = []
        self._counter = itertools.count()
        self._completed: list[Task] = []

    def submit(self, task: Task) -> None:
        """提交任务；相同优先级按提交顺序（FIFO）稳定出队。"""
        heapq.heappush(
            self._heap, (task.priority, next(self._counter), task.created_at, task)
        )

    def pop(self) -> Task | None:
        """取出最高优先级任务，队列为空返回 None。"""
        if not self._heap:
            return None
        return heapq.heappop(self._heap)[3]

    def run_next(self) -> Task | None:
        """取出并执行一个任务，记录到完成列表。"""
        task = self.pop()
        if task is not None:
            self._execute(task)
            self._completed.append(task)
        return task

    def run_all(self, max_tasks: int | None = None) -> list[Task]:
        """按优先级依次执行全部（或限量）任务。"""
        done: list[Task] = []
        while self._heap and (max_tasks is None or len(done) < max_tasks):
            task = self.run_next()
            if task is not None:
                done.append(task)
        return done

    @property
    def pending(self) -> int:
        """待执行任务数量。"""
        return len(self._heap)

    @property
    def completed(self) -> list[Task]:
        """已完成任务快照。"""
        return list(self._completed)

    @staticmethod
    def _execute(task: Task) -> None:
        """模拟任务执行（真实场景替换为 Agent 逻辑）。"""
        print(f"[执行] {task.name} (priority={task.priority}) {task.payload}")


if __name__ == "__main__":
    scheduler = TaskScheduler()
    scheduler.submit(Task("数据抓取", 3, payload="fetch"))
    scheduler.submit(Task("紧急告警", 1, payload="alert"))
    scheduler.submit(Task("报告生成", 2, payload="report"))
    scheduler.submit(Task("低优先清理", 5, payload="cleanup"))
    scheduler.submit(Task("次紧急修复", 1, payload="fix"))

    print(f"待执行: {scheduler.pending}")
    scheduler.run_all()
    print(f"已完成: {[t.name for t in scheduler.completed]}")
    print(f"剩余: {scheduler.pending}")
