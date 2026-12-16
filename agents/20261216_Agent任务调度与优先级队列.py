"""
Agent 任务调度与优先级队列
Auto-generated module skeleton.
"""

"""Agent 任务调度与优先级队列模块。2026-12-16"""
from __future__ import annotations

import heapq
import itertools
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple


@dataclass(order=True)
class Task:
    """单个 Agent 任务，按 (优先级, 入队序号) 排序。"""
    priority: int
    seq: int = field(compare=True)
    task_id: str = field(compare=False, default="")
    payload: Dict[str, Any] = field(compare=False, default_factory=dict)
    created_at: float = field(compare=False, default_factory=time.time)

    def __post_init__(self) -> None:
        self.task_id = self.task_id or f"task-{self.seq}"


def llm_placeholder(prompt: str) -> str:
    """LLM 调用占位函数，真实实现应替换为模型 SDK 调用。"""
    return f"[llm] {prompt}"


class TaskScheduler:
    """基于堆的优先级调度器：优先级数值越小越先执行，支持取消与重试。"""

    def __init__(self, max_retries: int = 1) -> None:
        self._heap: List[Tuple[int, int, Task]] = []
        self._counter = itertools.count()
        self._cancelled: set[str] = set()
        self._max_retries = max_retries

    def submit(self, task_id: str, priority: int = 5, payload: Optional[Dict[str, Any]] = None) -> Task:
        """提交任务；priority 越小越优先。"""
        task = Task(priority=priority, seq=next(self._counter), task_id=task_id, payload=payload or {})
        heapq.heappush(self._heap, (task.priority, task.seq, task))
        return task

    def cancel(self, task_id: str) -> bool:
        """标记任务取消，返回是否命中现存任务。"""
        if any(t.task_id == task_id for _, _, t in self._heap):
            self._cancelled.add(task_id)
            return True
        return False

    def pop(self) -> Optional[Task]:
        """取出下一个待执行任务，跳过已取消项。"""
        while self._heap:
            _, _, task = heapq.heappop(self._heap)
            if task.task_id in self._cancelled:
                self._cancelled.discard(task.task_id)
                continue
            return task
        return None

    def run(self, handler: Callable[[Task], Any]) -> List[Tuple[str, Any]]:
        """按优先级执行全部任务，失败时按 max_retries 重试并重新入队。"""
        results: List[Tuple[str, Any]] = []
        retries: Dict[str, int] = {}
        while (task := self.pop()) is not None:
            try:
                results.append((task.task_id, handler(task)))
            except Exception as exc:  # noqa: BLE001
                n = retries.get(task.task_id, 0)
                if n < self._max_retries:
                    retries[task.task_id] = n + 1
                    heapq.heappush(self._heap, (task.priority + 1, task.seq, task))
                else:
                    results.append((task.task_id, f"FAILED: {exc}"))
        return results


def demo_handler(task: Task) -> str:
    """演示用处理器：模拟任务执行。"""
    return llm_placeholder(str(task.payload.get("prompt", task.task_id)))


if __name__ == "__main__":
    sched = TaskScheduler(max_retries=1)
    sched.submit("summarize", priority=2, payload={"prompt": "总结今日日志"})
    sched.submit("translate", priority=1, payload={"prompt": "翻译文档"})
    sched.submit("cleanup", priority=9, payload={"prompt": "清理缓存"})
    sched.cancel("cleanup")
    for tid, out in sched.run(demo_handler):
        print(f"{tid}: {out}")
