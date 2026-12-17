"""
规划器 Planner：把目标拆解为子任务
Auto-generated module skeleton.
"""

"""Planner: 将顶层目标拆解为可执行的子任务，并支持依赖拓扑序执行。

日期标记: 2026-12-17
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


@dataclass
class Task:
    """单个子任务节点。"""
    id: str
    description: str
    depends: List[str] = field(default_factory=list)
    status: str = "pending"  # pending | done | failed
    result: Optional[str] = None


class Planner:
    """把目标拆解为子任务（DAG），并按依赖顺序调度执行。

    拆解逻辑由外部传入的 ``decomposer`` 提供，便于替换为 LLM 实现。
    """

    def __init__(self, decomposer: Callable[[str], List[Task]]) -> None:
        """decomposer: goal -> 任务列表，任务的 depends 指向其他任务 id。"""
        self._decomposer = decomposer
        self.tasks: Dict[str, Task] = {}

    def plan(self, goal: str) -> List[Task]:
        """拆解目标并校验依赖合法性，返回按拓扑序排列的任务列表。"""
        tasks = self._decomposer(goal)
        self.tasks = {t.id: t for t in tasks}
        for t in tasks:
            for dep in t.depends:
                if dep not in self.tasks:
                    raise ValueError(f"task {t.id} 依赖不存在的任务 {dep}")
        return self._topo_sort(tasks)

    def _topo_sort(self, tasks: List[Task]) -> List[Task]:
        """Kahn 算法；存在环时抛出 ValueError。"""
        indeg = {t.id: len(t.depends) for t in tasks}
        children: Dict[str, List[str]] = {t.id: [] for t in tasks}
        for t in tasks:
            for dep in t.depends:
                children[dep].append(t.id)
        queue = [tid for tid, d in indeg.items() if d == 0]
        order: List[Task] = []
        while queue:
            tid = queue.pop(0)
            order.append(self.tasks[tid])
            for cid in children[tid]:
                indeg[cid] -= 1
                if indeg[cid] == 0:
                    queue.append(cid)
        if len(order) != len(tasks):
            raise ValueError("任务依赖存在环，无法规划")
        return order

    def run(self, goal: str, executor: Callable[[Task], str]) -> List[Task]:
        """规划并依次执行；依赖失败则跳过并标记失败。"""
        order = self.plan(goal)
        for t in order:
            if any(self.tasks[d].status != "done" for d in t.depends):
                t.status, t.result = "failed", "依赖未完成"
                continue
            try:
                t.result = executor(t)
                t.status = "done"
            except Exception as exc:  # noqa: BLE001
                t.status, t.result = "failed", str(exc)
        return order


def _fake_decomposer(goal: str) -> List[Task]:
    """占位拆解器：真实场景可替换为 LLM 调用。"""
    return [
        Task("collect", f"收集与「{goal}」相关的资料"),
        Task("analyze", "分析资料并提炼要点", depends=["collect"]),
        Task("report", f"输出「{goal}」的结论报告", depends=["analyze"]),
    ]


if __name__ == "__main__":
    planner = Planner(_fake_decomposer)
    for task in planner.run("设计一个任务规划器", lambda t: f"完成: {t.description}"):
        print(f"[{task.status}] {task.id}: {task.result}")
