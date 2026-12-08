"""
ReAct 推理-行动循环的智能体骨架
Auto-generated module skeleton.
"""

"""ReAct 推理-行动循环智能体骨架 (2026-12-09)。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

Observation = str
Action = str


def call_llm(prompt: str) -> str:
    """占位 LLM 调用：真实实现替换为模型接口。"""
    return "Thought: 需要查询天气\nAction: get_weather:北京"


@dataclass
class Step:
    """单步 ReAct 记录：思考、行动与观察。"""
    thought: str
    action: Optional[str]
    observation: Optional[str] = None


class ReActAgent:
    """ReAct 推理-行动循环智能体骨架。

    循环流程：拼接历史 -> 调用 LLM -> 解析 Thought/Action ->
    若为 Final Answer 则终止，否则执行工具并记录观察。
    """

    def __init__(
        self,
        llm: Callable[[str], str],
        tools: Dict[str, Callable[[str], str]],
        system_prompt: str = "你是一个使用 ReAct 范式的智能体。",
        max_steps: int = 5,
    ) -> None:
        self._llm = llm
        self._tools = tools
        self._system_prompt = system_prompt
        self._max_steps = max_steps
        self.history: List[Step] = []

    def _build_prompt(self) -> str:
        lines = [self._system_prompt]
        for s in self.history:
            lines.append(f"Thought: {s.thought}")
            if s.action:
                lines.append(f"Action: {s.action}")
            if s.observation is not None:
                lines.append(f"Observation: {s.observation}")
        return "\n".join(lines)

    def _parse(self, text: str) -> Step:
        thought, action = "", None
        for line in text.splitlines():
            line = line.strip()
            if line.startswith("Thought:"):
                thought = line[len("Thought:"):].strip()
            elif line.startswith("Action:"):
                action = line[len("Action:"):].strip()
        return Step(thought=thought, action=action)

    def _run_tool(self, action: str) -> str:
        name, _, arg = action.partition(":")
        tool = self._tools.get(name.strip())
        return tool(arg.strip()) if tool else f"未知工具: {name}"

    def run(self, question: str) -> str:
        """执行完整的 ReAct 循环并返回最终答案。"""
        self.history.append(Step(thought=f"用户问题: {question}", action=None))
        for _ in range(self._max_steps):
            step = self._parse(self._llm(self._build_prompt()))
            if step.action is None:
                self.history.append(step)
                return step.thought or "无最终答案"
            step.observation = self._run_tool(step.action)
            self.history.append(step)
        return "达到最大步数，未得到最终答案"


if __name__ == "__main__":
    def get_weather(city: str) -> str:
        """演示用天气工具。"""
        return f"{city} 晴，25℃"

    agent = ReActAgent(llm=call_llm, tools={"get_weather": get_weather})
    print(agent.run("北京天气如何？"))
    for i, s in enumerate(agent.history, 1):
        print(f"[{i}] {s}")
