"""
agnet Loop 设计框架
Auto-generated module skeleton.
"""

"""Agent Loop 设计框架 (2026-12-24)。

提供最小化的 Agent 循环抽象: 思考 -> 行动 -> 观察 -> 终止判定。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class Step:
    """单轮循环记录。"""
    thought: str
    action: Optional[str]
    observation: Any


class AgentLoop:
    """通用 Agent 循环执行器。

    循环流程: planner 生成 (thought, action) -> tool 执行 action ->
    观察结果回填 -> should_continue 判定是否继续, 超过 max_steps 强制结束。
    """

    def __init__(
        self,
        planner: Callable[[str, List[Step]], tuple[str, Optional[str]]],
        tools: Dict[str, Callable[[str], Any]],
        should_continue: Callable[[List[Step]], bool],
        max_steps: int = 8,
    ) -> None:
        self._planner = planner
        self._tools = tools
        self._should_continue = should_continue
        self.max_steps = max_steps
        self.steps: List[Step] = []

    def _act(self, action: Optional[str]) -> Any:
        """执行工具调用, 未知工具或空动作返回 None。"""
        if not action:
            return None
        fn = self._tools.get(action)
        return fn(action) if fn else None

    def run(self, task: str) -> List[Step]:
        """执行主循环并返回全部步骤记录。"""
        self.steps = []
        for _ in range(self.max_steps):
            thought, action = self._planner(task, self.steps)
            obs = self._act(action)
            self.steps.append(Step(thought, action, obs))
            if not self._should_continue(self.steps):
                break
        return self.steps

    @property
    def trace(self) -> List[str]:
        """简要轨迹, 便于日志输出。"""
        return [f"{s.thought} | {s.action} -> {s.observation}" for s in self.steps]


if __name__ == "__main__":
    def demo_planner(task: str, history: List[Step]) -> tuple[str, Optional[str]]:
        """演示用规划器: 依次执行 echo 与 done。"""
        if not history:
            return ("先回显任务", "echo")
        if len(history) == 1:
            return ("任务已处理", "done")
        return ("完成", None)

    tools: Dict[str, Callable[[str], Any]] = {
        "echo": lambda _: "ok",
        "done": lambda _: "finished",
    }
    loop = AgentLoop(
        planner=demo_planner,
        tools=tools,
        should_continue=lambda steps: steps[-1].action != "done",
        max_steps=5,
    )
    final = loop.run("演示任务")
    print("步骤数:", len(final))
    for line in loop.trace:
        print(" -", line)
