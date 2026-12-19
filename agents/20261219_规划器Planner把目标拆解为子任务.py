"""
规划器 Planner：把目标拆解为子任务
Auto-generated module skeleton.
"""

# -*- coding: utf-8 -*-
"""Planner：把目标拆解为子任务，并支持简单依赖与执行编排。日期标记 2026-12-19。"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable, Dict, List
import re


@dataclass
class SubTask:
    """子任务节点，包含标识、描述、依赖与执行函数。"""
    id: str
    description: str
    depends_on: List[str] = field(default_factory=list)
    runner: Callable[[], str] | None = None


class Planner:
    """将高层目标拆解为有序子任务，并提供拓扑排序与执行能力。"""

    def __init__(self) -> None:
        self.tasks: Dict[str, SubTask] = {}

    def decompose(self, goal: str, max_steps: int = 3) -> List[SubTask]:
        """把目标拆解为不超过 max_steps 的子任务，按顺序建立依赖链。"""
        clean = re.sub(r"\s+", " ", goal).strip()
        parts = [p.strip() for p in re.split(r"[，,；;]|并且|然后|接着", clean) if p.strip()]
        if not parts:
            parts = [clean or "完成目标"]
        parts = parts[:max_steps]
        created: List[SubTask] = []
        prev: str | None = None
        for i, desc in enumerate(parts, 1):
            tid = f"T{i}"
            deps = [prev] if prev else []
            task = SubTask(tid, desc, deps, lambda d=desc: f"done:{d}")
            self.tasks[tid] = task
            created.append(task)
            prev = tid
        return created

    def plan(self) -> List[SubTask]:
        """按依赖关系返回拓扑排序后的任务列表；发现环则抛出 ValueError。"""
        order: List[SubTask] = []
        visiting: set[str] = set()
        visited: set[str] = set()

        def visit(tid: str) -> None:
            if tid in visited:
                return
            if tid in visiting:
                raise ValueError(f"任务依赖存在环: {tid}")
            visiting.add(tid)
            task = self.tasks[tid]
            for dep in task.depends_on:
                if dep not in self.tasks:
                    raise ValueError(f"未知依赖: {dep}")
                visit(dep)
            visiting.remove(tid)
            visited.add(tid)
            order.append(task)

        for tid in self.tasks:
            visit(tid)
        return order

    def run(self, stop_on_error: bool = True) -> Dict[str, str]:
        """执行计划中的任务，返回每个任务的执行结果。"""
        results: Dict[str, str] = {}
        for task in self.plan():
            try:
                results[task.id] = task.runner() if task.runner else "ok"
            except Exception as exc:  # noqa: BLE001
                results[task.id] = f"error:{exc}"
                if stop_on_error:
                    break
        return results


if __name__ == "__main__":
    planner = Planner()
    planner.decompose("收集资料，编写方案，然后提交评审")
    for subtask in planner.plan():
        print(subtask.id, subtask.description, subtask.depends_on)
    print(planner.run())
