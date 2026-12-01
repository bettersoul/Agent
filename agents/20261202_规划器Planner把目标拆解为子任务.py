"""
规划器 Planner：把目标拆解为子任务
Auto-generated module skeleton.
"""

"""规划器 Planner：把目标拆解为子任务。日期标记 2026-12-02。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


def call_llm(prompt: str) -> str:
    """占位 LLM 调用：返回按行分隔的子任务描述。"""
    return "确定需求\n设计接口\n实现逻辑\n编写测试"


@dataclass
class SubTask:
    """单个子任务节点，支持依赖与状态。"""
    id: int
    name: str
    deps: List[int] = field(default_factory=list)
    status: str = "pending"  # pending / running / done

    def __repr__(self) -> str:
        return f"SubTask({self.id}, {self.name!r}, deps={self.deps}, {self.status})"


class Planner:
    """把高层目标拆解为有依赖关系的子任务列表。

    通过可注入的 LLM 接口生成任务大纲，随后解析为 SubTask
    并按依赖关系提供执行顺序，便于下游 Agent 逐项调用。
    """

    def __init__(self, llm: Optional[Callable[[str], str]] = None) -> None:
        self._llm: Callable[[str], str] = llm or call_llm
        self.tasks: List[SubTask] = []

    def plan(self, goal: str) -> List[SubTask]:
        """根据目标生成子任务，默认串行依赖前一个任务。"""
        prompt = f"请把目标拆解为 3-6 个子任务，每行一个：{goal}"
        lines = [ln.strip() for ln in self._llm(prompt).splitlines() if ln.strip()]
        self.tasks = [
            SubTask(id=i, name=name, deps=[] if i == 0 else [i - 1])
            for i, name in enumerate(lines)
        ]
        return self.tasks

    def execution_order(self) -> List[SubTask]:
        """拓扑排序返回可执行顺序，检测循环依赖。"""
        indeg: Dict[int, int] = {t.id: len(t.deps) for t in self.tasks}
        by_id: Dict[int, SubTask] = {t.id: t for t in self.tasks}
        children: Dict[int, List[int]] = {t.id: [] for t in self.tasks}
        for t in self.tasks:
            for d in t.deps:
                if d in children:
                    children[d].append(t.id)
        ready = [i for i, n in indeg.items() if n == 0]
        order: List[SubTask] = []
        while ready:
            cur = ready.pop(0)
            order.append(by_id[cur])
            for c in children[cur]:
                indeg[c] -= 1
                if indeg[c] == 0:
                    ready.append(c)
        if len(order) != len(self.tasks):
            raise ValueError("检测到循环依赖，无法生成执行顺序")
        return order

    def mark_done(self, task_id: int) -> None:
        """将指定任务标记为完成。"""
        for t in self.tasks:
            if t.id == task_id:
                t.status = "done"
                return
        raise KeyError(f"任务不存在: {task_id}")


if __name__ == '__main__':
    planner = Planner()
    for idx, task in enumerate(planner.plan("开发一个任务规划器模块"), 1):
        print(f"{idx}. {task.name} (deps={task.deps})")
    print("\n执行顺序:")
    for task in planner.execution_order():
        planner.mark_done(task.id)
        print(f"  [{task.status}] {task.name}")
