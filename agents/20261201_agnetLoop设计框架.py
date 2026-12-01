"""
agnet Loop 设计框架
Auto-generated module skeleton.
"""

"""Agent Loop 设计框架 (2026-12-01).

提供最小可运行的 Agent 循环抽象：规划、执行、观察、终止。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class Step:
    """单次循环步骤的记录。"""
    index: int
    action: str
    observation: Any


def _fake_llm(prompt: str) -> str:
    """占位 LLM 调用，真实场景替换为模型接口。"""
    if "done" in prompt.lower():
        return "done"
    return f"action: search({prompt!r})"


class AgentLoop:
    """Agent 主循环：驱动思考-行动-观察直到满足终止条件。

    参数:
        planner: 将历史轨迹转换为下一步动作字符串的函数。
        executor: 执行动作并返回观察结果的函数。
        max_steps: 最大循环次数，防止无限循环。
    """

    def __init__(
        self,
        planner: Callable[[List[Step]], str],
        executor: Callable[[str], Any],
        max_steps: int = 5,
    ) -> None:
        self.planner = planner
        self.executor = executor
        self.max_steps = max_steps
        self.trace: List[Step] = []

    def _terminal(self, action: str) -> bool:
        """判断动作是否表示结束。"""
        return action.strip().lower() in {"done", "finish", "stop"}

    def run(self, task: str) -> Dict[str, Any]:
        """执行循环并返回最终结果与轨迹。"""
        self.trace = []
        for i in range(self.max_steps):
            action = self.planner(self.trace)
            if self._terminal(action):
                return {"status": "done", "steps": i, "trace": self.trace,
                        "result": task}
            observation = self.executor(action)
            self.trace.append(Step(i, action, observation))
        return {"status": "max_steps", "steps": self.max_steps,
                "trace": self.trace, "result": None}


if __name__ == "__main__":
    def planner(trace: List[Step]) -> str:
        """简单规划器：根据已执行步数决定是否结束。"""
        return "done" if len(trace) >= 2 else _fake_llm(f"step {len(trace)}")

    def executor(action: str) -> str:
        """模拟工具执行。"""
        return f"observed<{action}>"

    loop = AgentLoop(planner, executor, max_steps=4)
    outcome = loop.run("查询天气")
    for s in outcome["trace"]:
        print(s.index, s.action, "->", s.observation)
    print("status:", outcome["status"], "steps:", outcome["steps"])
