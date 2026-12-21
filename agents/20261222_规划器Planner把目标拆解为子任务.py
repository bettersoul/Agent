"""
规划器 Planner：把目标拆解为子任务
Auto-generated module skeleton.
"""

"""规划器 Planner：把目标拆解为子任务（2026-12-22）。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional


@dataclass
class SubTask:
    """单个子任务。"""
    id: str
    title: str
    deps: List[str] = field(default_factory=list)
    done: bool = False


class Planner:
    """把高层目标拆解为有序子任务，并支持拓扑排序与进度跟踪。

    llm_fn 为占位函数，接收目标文本返回子任务描述列表。
    """

    def __init__(self, llm_fn: Optional[Callable[[str], List[str]]] = None) -> None:
        self._llm: Callable[[str], List[str]] = llm_fn or self._default_llm
        self.tasks: List[SubTask] = []

    @staticmethod
    def _default_llm(goal: str) -> List[str]:
        """占位 LLM 调用：按目标生成示例子任务。"""
        return [f"分析目标：{goal}", "拆解关键步骤", "执行并验证结果"]

    def plan(self, goal: str) -> List[SubTask]:
        """调用 LLM 拆解目标，生成带顺序依赖的子任务列表。"""
        titles = self._llm(goal)
        self.tasks = []
        prev: Optional[str] = None
        for i, title in enumerate(titles):
            tid = f"t{i + 1}"
            deps = [prev] if prev else []
            self.tasks.append(SubTask(id=tid, title=title, deps=deps))
            prev = tid
        return self.tasks

    def ready(self) -> List[SubTask]:
        """返回当前可执行的子任务（依赖均已完成且自身未完成）。"""
        done = {t.id for t in self.tasks if t.done}
        return [t for t in self.tasks if not t.done and all(d in done for d in t.deps)]

    def complete(self, task_id: str) -> bool:
        """将指定子任务标记为完成，不存在则返回 False。"""
        for t in self.tasks:
            if t.id == task_id:
                t.done = True
                return True
        return False

    def progress(self) -> float:
        """返回完成进度（0.0~1.0）。"""
        if not self.tasks:
            return 0.0
        return sum(t.done for t in self.tasks) / len(self.tasks)


if __name__ == "__main__":
    planner = Planner()
    tasks = planner.plan("部署一个带监控的 Web 服务")
    for t in tasks:
        print(f"{t.id}: {t.title} deps={t.deps}")
    while planner.ready():
        task = planner.ready()[0]
        planner.complete(task.id)
        print(f"完成 {task.id}，进度 {planner.progress():.0%}")
