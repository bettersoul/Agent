"""
规划器 Planner：把目标拆解为子任务
Auto-generated module skeleton.
"""

"""Planner：把目标拆解为子任务 (2026-12-20)。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


def llm_call(prompt: str) -> str:
    """LLM 占位函数：真实环境中替换为模型调用。"""
    return prompt


@dataclass
class Subtask:
    """单个子任务。"""
    name: str
    deps: List[str] = field(default_factory=list)
    done: bool = False


class Planner:
    """把高层目标拆解为带依赖关系的子任务序列。

    通过可注入的 ``llm`` 生成任务描述，并解析为 Subtask 列表；
    支持按依赖顺序执行与简单重规划。
    """

    def __init__(self, llm: Callable[[str], str] = llm_call) -> None:
        self._llm = llm
        self.tasks: List[Subtask] = []

    def plan(self, goal: str) -> List[Subtask]:
        """将 goal 拆解为子任务列表，格式每行 'name | dep1,dep2'。"""
        raw = self._llm(f"拆解目标: {goal}")
        tasks: List[Subtask] = []
        for line in raw.splitlines():
            line = line.strip()
            if not line:
                continue
            name, _, deps = line.partition("|")
            tasks.append(Subtask(
                name=name.strip(),
                deps=[d.strip() for d in deps.split(",") if d.strip()],
            ))
        self.tasks = tasks
        return tasks

    def ready_tasks(self) -> List[Subtask]:
        """返回依赖均已完成的待执行子任务。"""
        done = {t.name for t in self.tasks if t.done}
        return [t for t in self.tasks
                if not t.done and all(d in done for d in t.deps)]

    def execute(self, runner: Callable[[Subtask], bool]) -> Dict[str, bool]:
        """按依赖顺序执行，返回每个任务的结果。"""
        results: Dict[str, bool] = {}
        while True:
            pending = self.ready_tasks()
            if not pending:
                break
            for task in pending:
                ok = runner(task)
                task.done = ok
                results[task.name] = ok
        return results

    def is_complete(self) -> bool:
        """所有子任务是否均已完成。"""
        return bool(self.tasks) and all(t.done for t in self.tasks)


if __name__ == "__main__":
    def fake_llm(prompt: str) -> str:
        return "\n".join([
            "收集需求 |",
            "设计方案 | 收集需求",
            "编写代码 | 设计方案",
            "运行测试 | 编写代码",
        ])

    planner = Planner(llm=fake_llm)
    for t in planner.plan("构建一个待办事项应用"):
        print(f"任务: {t.name} 依赖: {t.deps}")

    def runner(t: Subtask) -> bool:
        print(f"执行 {t.name} ...")
        return True

    print("结果:", planner.execute(runner))
    print("是否完成:", planner.is_complete())
