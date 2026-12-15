"""
ReAct 推理-行动循环的智能体骨架
Auto-generated module skeleton.
"""

"""ReAct 推理-行动循环智能体骨架。日期标记: 2026-12-16。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List


@dataclass
class Step:
    """单步记录: 推理、行动与观测。"""

    thought: str
    action: str
    observation: str


class ReActAgent:
    """ReAct 智能体骨架: 交替执行 Thought -> Action -> Observation 循环。

    通过注入 llm_fn 与工具表实现解耦, 便于替换真实 LLM 与工具实现。
    """

    def __init__(
        self,
        llm_fn: Callable[[List[Step], str], str],
        tools: Dict[str, Callable[[str], str]] | None = None,
        max_steps: int = 5,
    ) -> None:
        self.llm_fn = llm_fn
        self.tools: Dict[str, Callable[[str], str]] = tools or {}
        self.max_steps = max_steps
        self.history: List[Step] = []

    def run(self, question: str) -> str:
        """运行推理-行动循环, 返回最终答案或超步提示。"""
        self.history = []
        for _ in range(self.max_steps):
            raw = self.llm_fn(self.history, question)
            thought, action, arg = self._parse(raw)
            if action.lower() == "finish":
                self.history.append(Step(thought, action, arg))
                return arg
            observation = self.act(action, arg)
            self.history.append(Step(thought, action, observation))
        return "达到最大步数仍未得到最终答案"

    def act(self, action: str, arg: str) -> str:
        """调度工具执行行动, 返回观测字符串。"""
        fn = self.tools.get(action)
        if fn is None:
            return f"未知工具: {action}"
        try:
            return str(fn(arg))
        except Exception as exc:  # noqa: BLE001
            return f"工具执行失败: {exc}"

    @staticmethod
    def _parse(raw: str) -> tuple[str, str, str]:
        """解析 LLM 输出, 格式为 Thought/Action/Action Input 三行。"""
        thought = action = arg = ""
        for line in raw.splitlines():
            key, _, val = line.partition(":")
            key = key.strip().lower()
            if key == "thought":
                thought = val.strip()
            elif key == "action":
                action = val.strip()
            elif key == "action input":
                arg = val.strip()
        return thought, action or "finish", arg


def mock_llm(history: List[Step], question: str) -> str:
    """占位 LLM: 首步调用计算器, 次步给出最终答案。"""
    if not history:
        return "Thought: 需要计算\nAction: calc\nAction Input: 2+3"
    return f"Thought: 已有结果\nAction: finish\nAction Input: {history[-1].observation}"


if __name__ == "__main__":
    agent = ReActAgent(
        llm_fn=mock_llm,
        tools={"calc": lambda expr: str(eval(expr))},
    )
    print(agent.run("2+3 等于多少?"))
    for step in agent.history:
        print(f"- {step.thought} | {step.action} -> {step.observation}")
