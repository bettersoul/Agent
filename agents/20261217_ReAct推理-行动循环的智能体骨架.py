"""
ReAct 推理-行动循环的智能体骨架
Auto-generated module skeleton.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List

__date__ = "2026-12-17"


@dataclass
class Step:
    """单步 ReAct 记录：思考、行动与观察。"""

    thought: str
    action: str
    action_input: str
    observation: str = ""


class ReActAgent:
    """ReAct 推理-行动循环的智能体骨架。

    每轮先由 LLM 生成「思考+行动」，再调度工具得到观察，
    直到模型给出最终答案或达到最大步数。
    """

    def __init__(
        self,
        llm: Callable[[List[Step], str], str],
        tools: Dict[str, Callable[[str], str]],
        max_steps: int = 5,
    ) -> None:
        self.llm = llm
        self.tools = tools
        self.max_steps = max_steps
        self.history: List[Step] = []

    def _parse(self, raw: str) -> tuple[str, str, str]:
        """从模型输出中解析思考、行动名与输入。"""
        thought, action, action_input = raw.partition("\nAction: ")
        action, _, action_input = action.partition("\nAction Input: ")
        return thought.strip(), action.strip(), action_input.strip()

    def run(self, query: str) -> str:
        """执行 ReAct 循环，返回最终答案。"""
        self.history.clear()
        for _ in range(self.max_steps):
            raw = self.llm(self.history, query)
            if raw.startswith("Final Answer:"):
                return raw.split("Final Answer:", 1)[1].strip()
            thought, action, action_input = self._parse(raw)
            observation = self._dispatch(action, action_input)
            self.history.append(Step(thought, action, action_input, observation))
        return "已达到最大步数，未能得出结论。"

    def _dispatch(self, action: str, action_input: str) -> str:
        """执行工具调用并返回观察结果。"""
        tool = self.tools.get(action)
        if tool is None:
            return f"未知工具: {action}"
        try:
            return str(tool(action_input))
        except Exception as exc:  # 工具异常以观察形式反馈给模型
            return f"工具执行失败: {exc}"


def fake_llm(history: List[Step], query: str) -> str:
    """占位的 LLM 调用，按历史步数模拟推理过程。"""
    if not history:
        return f"Thought: 需要计算 {query}\nAction: calc\nAction Input: {query}"
    last = history[-1]
    return f"Final Answer: 计算结果是 {last.observation}"


def calc(expr: str) -> str:
    """简单的四则运算工具（仅演示）。"""
    allowed = set("0123456789.+-*/() ")
    if not set(expr) <= allowed:
        raise ValueError("非法字符")
    return str(eval(expr))  # noqa: S307  演示用途


if __name__ == "__main__":
    agent = ReActAgent(llm=fake_llm, tools={"calc": calc}, max_steps=3)
    print(agent.run("2 * (3 + 4)"))
    for step in agent.history:
        print(f"Thought={step.thought} | Action={step.action} | Obs={step.observation}")
