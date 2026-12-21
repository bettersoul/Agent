"""
规划器 Planner：把目标拆解为子任务
Auto-generated module skeleton.
"""

"""规划器 Planner：把目标拆解为子任务（2026-12-22）。"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable, List


@dataclass
class SubTask:
    """单个子任务。"""
    name: str
    instruction: str
    deps: List[str] = field(default_factory=list)
    done: bool = False


class Planner:
    """把高层目标拆解为可执行的子任务列表。

    支持自定义拆分函数；未提供时使用简单的按分句规则拆分。
    """

    def __init__(self, splitter: Callable[[str], List[str]] | None = None) -> None:
        self._splitter = splitter or self._default_splitter
        self.tasks: List[SubTask] = []

    @staticmethod
    def _default_splitter(goal: str) -> List[str]:
        """按中文/英文分号与句号拆分目标。"""
        parts = [p.strip() for p in goal.replace("；", ";").replace("。", ".").replace(";", ".").split(".")]
        return [p for p in parts if p]

    def plan(self, goal: str) -> List[SubTask]:
        """拆解目标并返回有序子任务。"""
        pieces = self._splitter(goal)
        self.tasks = [SubTask(name=f"step_{i + 1}", instruction=p) for i, p in enumerate(pieces)]
        for i, task in enumerate(self.tasks):
            task.deps = [self.tasks[i - 1].name] if i > 0 else []
        return self.tasks

    def complete(self, name: str) -> bool:
        """标记子任务完成，返回是否成功。"""
        for task in self.tasks:
            if task.name == name:
                task.done = True
                return True
        return False

    def pending(self) -> List[SubTask]:
        """返回尚未完成且依赖已满足的子任务。"""
        done = {t.name for t in self.tasks if t.done}
        return [t for t in self.tasks if not t.done and set(t.deps) <= done]


if __name__ == '__main__':
    planner = Planner()
    for subtask in planner.plan("收集需求；设计方案；实现代码。运行测试"):
        print(f"{subtask.name}: {subtask.instruction} deps={subtask.deps}")
    planner.complete("step_1")
    print("pending:", [t.name for t in planner.pending()])
