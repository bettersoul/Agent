"""
规划器 Planner：把目标拆解为子任务
Auto-generated module skeleton.
"""

"""规划器 Planner：把目标拆解为子任务 (2026-12-08)。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional


@dataclass
class SubTask:
    """单个子任务，包含描述、依赖与状态。"""
    name: str
    description: str
    depends_on: List[str] = field(default_factory=list)
    done: bool = False


class Planner:
    """将高层目标拆解为有序子任务，并可逐步执行与追踪进度。

    LLM 调用通过注入的 `decompose_fn` 占位函数完成，
    便于替换为真实模型实现与单元测试。
    """

    def __init__(self, decompose_fn: Optional[Callable[[str], List[SubTask]]] = None) -> None:
        self._decompose_fn = decompose_fn or self._default_decompose
        self.tasks: List[SubTask] = []

    @staticmethod
    def _default_decompose(goal: str) -> List[SubTask]:
        """占位拆解函数：实际应由 LLM 返回结构化子任务。"""
        return [
            SubTask("分析目标", f"理解目标：{goal}"),
            SubTask("制定方案", "确定实现路径", ["分析目标"]),
            SubTask("执行方案", "落地具体步骤", ["制定方案"]),
            SubTask("验收结果", "检查是否达成目标", ["执行方案"]),
        ]

    def plan(self, goal: str) -> List[SubTask]:
        """根据目标生成子任务列表并重置状态。"""
        if not goal.strip():
            raise ValueError("目标不能为空")
        self.tasks = self._decompose_fn(goal)
        return self.tasks

    def _deps_satisfied(self, task: SubTask) -> bool:
        """检查任务的所有依赖是否已完成。"""
        index = {t.name: t for t in self.tasks}
        return all(index[d].done for d in task.depends_on if d in index)

    def next_task(self) -> Optional[SubTask]:
        """返回下一个可执行的未完成任务。"""
        for task in self.tasks:
            if not task.done and self._deps_satisfied(task):
                return task
        return None

    def complete(self, name: str) -> bool:
        """标记指定任务为完成，若不存在返回 False。"""
        for task in self.tasks:
            if task.name == name:
                task.done = True
                return True
        return False

    def is_finished(self) -> bool:
        """所有子任务是否都已完成。"""
        return bool(self.tasks) and all(t.done for t in self.tasks)

    def progress(self) -> str:
        """返回任务进度摘要字符串。"""
        total = len(self.tasks)
        done = sum(t.done for t in self.tasks)
        return f"{done}/{total} 已完成"


if __name__ == "__main__":
    planner = Planner()
    planner.plan("上线一个智能问答助手")
    while not planner.is_finished():
        task = planner.next_task()
        if task is None:
            print("存在循环依赖或无法继续")
            break
        print(f"执行：{task.name} -> {task.description}")
        planner.complete(task.name)
        print("进度：", planner.progress())
    print("全部完成" if planner.is_finished() else "未完成")
