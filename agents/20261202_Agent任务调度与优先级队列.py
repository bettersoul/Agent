"""
Agent 任务调度与优先级队列
Auto-generated module skeleton.
"""

"""Agent 任务调度与优先级队列模块。

日期: 2026-12-02
使用标准库 heapq 实现带优先级的任务调度器，支持延迟执行、任务取消与结果回收。
"""

from __future__ import annotations

import heapq
import itertools
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass(order=True)
class _Task:
    """内部任务包装，order=True 使 heapq 直接按 priority 比较。"""

    priority: int
    seq: int
    name: str = field(compare=False)
    fn: Callable[[], Any] = field(compare=False)
    run_at: float = field(compare=False, default=0.0)
    cancelled: bool = field(compare=False, default=False)


class TaskScheduler:
    """基于优先级的 Agent 任务调度器。

    数值越小优先级越高；同优先级按入队顺序 FIFO。
    支持延迟执行（delay 秒）与取消。
    """

    def __init__(self) -> None:
        self._heap: List[_Task] = []
        self._counter = itertools.count()
        self._by_name: Dict[str, _Task] = {}

    def schedule(
        self,
        name: str,
        fn: Callable[[], Any],
        priority: int = 10,
        delay: float = 0.0,
    ) -> None:
        """将任务加入队列。同名任务会被覆盖（旧任务标记取消）。"""
        if name in self._by_name:
            self._by_name[name].cancelled = True
        task = _Task(
            priority=priority,
            seq=next(self._counter),
            name=name,
            fn=fn,
            run_at=time.monotonic() + max(0.0, delay),
        )
        self._by_name[name] = task
        heapq.heappush(self._heap, task)

    def cancel(self, name: str) -> bool:
        """取消指定任务，返回是否命中。"""
        task = self._by_name.get(name)
        if task is None or task.cancelled:
            return False
        task.cancelled = True
        return True

    def run_next(self) -> Optional[Any]:
        """取出并执行一个到期任务，无可用任务时返回 None。"""
        now = time.monotonic()
        while self._heap:
            task = self._heap[0]
            if task.cancelled:
                heapq.heappop(self._heap)
                continue
            if task.run_at > now:
                return None  # 最高优先级任务尚未到期
            heapq.heappop(self._heap)
            self._by_name.pop(task.name, None)
            return task.fn()
        return None

    def run_until_idle(self, max_loops: int = 1000) -> List[Any]:
        """循环执行直到队列为空或无到期任务。"""
        results: List[Any] = []
        for _ in range(max_loops):
            result = self.run_next()
            if result is None:
                break
            results.append(result)
        return results

    def pending(self) -> List[tuple[int, str]]:
        """返回未取消任务的 (priority, name) 列表，按执行顺序排列。"""
        items = [(t.priority, t.seq, t.name) for t in self._heap if not t.cancelled]
        return [(p, n) for p, _, n in sorted(items)]


if __name__ == '__main__':
    scheduler = TaskScheduler()

    def make_agent(tag: str) -> Callable[[], str]:
        return lambda: f"agent[{tag}] done"

    scheduler.schedule("low", make_agent("low"), priority=50)
    scheduler.schedule("high", make_agent("high"), priority=1)
    scheduler.schedule("mid", make_agent("mid"), priority=20)
    scheduler.schedule("later", make_agent("later"), priority=2, delay=0.2)
    scheduler.schedule("high", make_agent("high-v2"), priority=1)  # 覆盖旧 high
    scheduler.cancel("mid")

    print("pending:", scheduler.pending())
    print("first:", scheduler.run_next())
    print("second:", scheduler.run_next())
    print("third (delay not ready):", scheduler.run_next())
    time.sleep(0.25)
    print("after sleep:", scheduler.run_until_idle())
    print("final pending:", scheduler.pending())
