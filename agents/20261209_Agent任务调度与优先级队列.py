"""
Agent 任务调度与优先级队列
Auto-generated module skeleton.
"""

"""Agent 任务调度与优先级队列模块 (2026-12-09)。"""

import heapq
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass(order=True)
class Task:
    """可调度任务，按优先级升序排列（数值越小优先级越高）。"""
    priority: int
    seq: int = field(compare=True)
    name: str = field(compare=False)
    fn: Callable[..., Any] = field(compare=False, repr=False)
    state: str = field(default="pending", compare=False)


class TaskScheduler:
    """基于堆的 Agent 任务调度器，支持优先级、撤销与统计。"""

    def __init__(self) -> None:
        self._heap: List[Task] = []
        self._seq = 0
        self._cancelled: Dict[int, bool] = {}
        self.done = 0
        self.failed = 0

    def submit(self, name: str, fn: Callable[..., Any], priority: int = 10) -> Task:
        """提交任务，返回任务句柄。"""
        task = Task(priority=priority, seq=self._seq, name=name, fn=fn)
        self._seq += 1
        heapq.heappush(self._heap, task)
        return task

    def cancel(self, task: Task) -> None:
        """惰性撤销：标记后出队时跳过。"""
        if task.state == "pending":
            task.state = "cancelled"
            self._cancelled[task.seq] = True

    def pop(self) -> Optional[Task]:
        """取出最高优先级有效任务，无任务返回 None。"""
        while self._heap:
            task = heapq.heappop(self._heap)
            if task.state == "cancelled":
                continue
            return task
        return None

    def run_next(self) -> Optional[str]:
        """执行下一个任务，返回任务名。"""
        task = self.pop()
        if task is None:
            return None
        try:
            task.fn()
            task.state = "done"
            self.done += 1
        except Exception:
            task.state = "failed"
            self.failed += 1
        return task.name

    def run_all(self) -> List[str]:
        """按优先级执行全部任务。"""
        executed: List[str] = []
        while (name := self.run_next()) is not None:
            executed.append(name)
        return executed

    def __len__(self) -> int:
        return len(self._heap)


if __name__ == "__main__":
    sched = TaskScheduler()
    log: List[str] = []

    def make(label: str) -> Callable[[], None]:
        return lambda: log.append(label)

    sched.submit("low", make("low"), priority=30)
    sched.submit("high", make("high"), priority=1)
    sched.submit("mid", make("mid"), priority=15)
    bad = sched.submit("cancel_me", make("cancel_me"), priority=5)
    sched.cancel(bad)

    print("队列长度:", len(sched))
    order = sched.run_all()
    print("执行顺序:", order)
    print("实际日志:", log)
    print(f"成功={sched.done} 失败={sched.failed}")
    time.sleep(0)
