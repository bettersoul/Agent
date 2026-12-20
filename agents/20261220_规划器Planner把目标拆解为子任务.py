"""
规划器 Planner：把目标拆解为子任务
Auto-generated module skeleton.
"""

"""Planner: 把目标拆解为子任务。日期标记 2026-12-20。"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


def llm_call(prompt: str) -> str:
    """占位 LLM 调用：返回 JSON 形式的子任务列表。"""
    return json.dumps([{"id": "t1", "title": "调研并收集资料", "deps": []},
                       {"id": "t2", "title": "实现核心逻辑", "deps": ["t1"]},
                       {"id": "t3", "title": "编写测试并验证", "deps": ["t2"]}],
                      ensure_ascii=False)


@dataclass
class Task:
    """一个可执行的子任务节点。"""
    id: str
    title: str
    deps: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {"id": self.id, "title": self.title, "deps": list(self.deps)}


class Planner:
    """把高层目标拆解为带依赖关系的子任务列表，并给出执行顺序。"""

    def __init__(self, llm: Optional[Callable[[str], str]] = None) -> None:
        self._llm = llm or llm_call

    def plan(self, goal: str, max_tasks: int = 8) -> List[Task]:
        """调用 LLM 生成子任务；解析失败则退化为单任务方案。"""
        prompt = (f"将目标拆解为不超过 {max_tasks} 个子任务，"
                  f"返回 JSON 数组，元素含 id/title/deps。目标：{goal}")
        try:
            raw = self._llm(prompt)
            items = json.loads(raw)
            tasks = [Task(str(i["id"]), str(i["title"]), [str(d) for d in i.get("deps", [])])
                     for i in items][:max_tasks]
            return tasks or [Task("t1", goal)]
        except (json.JSONDecodeError, KeyError, TypeError):
            return [Task("t1", goal)]

    @staticmethod
    def order(tasks: List[Task]) -> List[Task]:
        """拓扑排序；存在环时按原始顺序追加剩余节点。"""
        index = {t.id: t for t in tasks}
        pending = {t.id: set(d for d in t.deps if d in index) for t in tasks}
        result: List[Task] = []
        while pending:
            ready = [tid for tid, deps in pending.items() if not deps]
            if not ready:
                result.extend(index[tid] for tid in pending)
                break
            for tid in ready:
                result.append(index[tid])
                pending.pop(tid)
            for deps in pending.values():
                deps.difference_update(ready)
        return result

    def run(self, goal: str) -> List[Dict[str, Any]]:
        """一键拆解并排序，返回可序列化结果。"""
        return [t.to_dict() for t in self.order(self.plan(goal))]


if __name__ == "__main__":
    planner = Planner()
    for step, task in enumerate(planner.run("构建一个模块化的 AI Agent 框架"), 1):
        print(f"{step}. [{task['id']}] {task['title']} <- {task['deps']}")
