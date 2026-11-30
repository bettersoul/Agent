"""
规划器 Planner：把目标拆解为子任务
Auto-generated module skeleton.
"""

"""规划器 Planner：把高层目标拆解为可执行的子任务。

日期标记：2026-12-01
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional


@dataclass
class Task:
    """一个子任务节点。"""

    desc: str
    deps: List[int] = field(default_factory=list)  # 依赖的子任务索引
    done: bool = False


def _default_decompose(goal: str) -> List[str]:
    """占位拆解函数：真实场景可替换为 LLM 调用。"""
    parts = [p.strip() for p in goal.replace("，", ",").split(",") if p.strip()]
    return parts or [goal]


class Planner:
    """将目标拆解为有序子任务，并支持按依赖顺序执行。"""

    def __init__(self, decompose: Optional[Callable[[str], List[str]]] = None) -> None:
        self._decompose = decompose or _default_decompose
        self.tasks: List[Task] = []

    def plan(self, goal: str) -> List[Task]:
        """把目标拆解为串行子任务，返回任务列表。"""
        descs = self._decompose(goal)
        self.tasks = [Task(desc=descs[0])]
        for i, desc in enumerate(descs[1:], start=1):
            self.tasks.append(Task(desc=desc, deps=[i - 1]))
        return self.tasks

    def ready(self) -> List[int]:
        """返回当前可执行（依赖已完成）的任务索引。"""
        return [
            i
            for i, t in enumerate(self.tasks)
            if not t.done and all(self.tasks[d].done for d in t.deps)
        ]

    def run(self, executor: Callable[[str], bool]) -> List[str]:
        """按依赖顺序执行所有任务，返回执行日志。"""
        log: List[str] = []
        while True:
            ready = self.ready()
            if not ready:
                break
            for i in ready:
                task = self.tasks[i]
                ok = executor(task.desc)
                task.done = ok
                log.append(f"[{'OK' if ok else 'FAIL'}] {task.desc}")
                if not ok:
                    return log
        return log


if __name__ == "__main__":
    planner = Planner()
    goal = "调研需求,设计方案,编写代码,测试上线"
    print("目标:", goal)
    for t in planner.plan(goal):
        print(f"  子任务: {t.desc}  依赖: {t.deps}")

    def fake_executor(desc: str) -> bool:
        print(f"  执行 -> {desc}")
        return True

    print("执行日志:")
    for line in planner.run(fake_executor):
        print(" ", line)
