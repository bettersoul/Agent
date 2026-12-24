"""
ReAct 推理-行动循环的智能体骨架
Auto-generated module skeleton.
"""

"""ReAct 推理-行动循环的智能体骨架 (2026-12-24)。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple


@dataclass
class Step:
    """单步记录：模型思考、所选行动与观察结果。"""
    thought: str
    action: str
    action_input: str
    observation: str = ""


def fake_llm(prompt: str) -> str:
    """占位 LLM：按 prompt 末尾关键词返回 ReAct 格式文本。"""
    if "计算" in prompt:
        return "Thought: 需要做加法\nAction: calc\nAction Input: 2 + 3"
    if "最终答案" not in prompt:
        return "Thought: 观察已足够\nAction: final\nAction Input: 结果是 5"
    return "Thought: 完成\nAction: final\nAction Input: 5"


class ReActAgent:
    """ReAct 智能体：交替执行思考-行动-观察，直到给出最终答案。"""

    def __init__(
        self,
        llm: Callable[[str], str],
        tools: Dict[str, Callable[[str], str]],
        max_steps: int = 5,
    ) -> None:
        self.llm = llm
        self.tools = tools
        self.max_steps = max_steps
        self.trace: List[Step] = []

    @staticmethod
    def _parse(text: str) -> Tuple[str, str, str]:
        """解析 Thought / Action / Action Input 三段文本。"""
        fields: Dict[str, str] = {"Thought": "", "Action": "", "Action Input": ""}
        for line in text.splitlines():
            for key in fields:
                if line.startswith(f"{key}:"):
                    fields[key] = line.split(":", 1)[1].strip()
        return fields["Thought"], fields["Action"], fields["Action Input"]

    def _observe(self, action: str, action_input: str) -> str:
        """执行工具调用并返回观察文本。"""
        tool = self.tools.get(action)
        if tool is None:
            return f"Error: 未知工具 {action}"
        try:
            return tool(action_input)
        except Exception as exc:  # 工具异常转成观察，避免循环中断
            return f"Error: {exc}"

    def run(self, question: str) -> str:
        """运行主循环，返回最终答案。"""
        history = f"Question: {question}"
        for _ in range(self.max_steps):
            thought, action, action_input = self._parse(self.llm(history))
            if action == "final":
                self.trace.append(Step(thought, action, action_input))
                return action_input
            observation = self._observe(action, action_input)
            self.trace.append(Step(thought, action, action_input, observation))
            history += (
                f"\nThought: {thought}\nAction: {action}"
                f"\nAction Input: {action_input}\nObservation: {observation}"
            )
        return "达到最大步数仍未得出答案"


if __name__ == "__main__":
    def calc(expr: str) -> str:
        """安全执行加减法表达式。"""
        allowed = set("0123456789+-. ")
        if not set(expr) <= allowed:
            raise ValueError("非法表达式")
        return str(eval(expr))

    agent = ReActAgent(llm=fake_llm, tools={"calc": calc})
    print(agent.run("计算 2 + 3"))
    for s in agent.trace:
        print(f"[{s.action}] {s.action_input} -> {s.observation}")
