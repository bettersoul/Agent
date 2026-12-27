"""
ReAct 推理-行动循环的智能体骨架
Auto-generated module skeleton.
"""

"""ReAct 推理-行动循环智能体骨架。日期标记: 2026-12-27"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


def call_llm(prompt: str) -> str:  # 占位: 真实实现替换为 LLM 调用
    return 'Thought: 我需要查询天气\nAction: get_weather\nAction Input: {"city": "Beijing"}'


@dataclass
class Step:
    """单步推理记录。"""
    thought: str
    action: Optional[str] = None
    action_input: str = ""
    observation: str = ""


class ReActAgent:
    """ReAct 智能体: 交替产生 Thought/Action 并执行工具，直到返回 Final Answer。"""

    def __init__(self, tools: Dict[str, Callable[[str], str]], max_steps: int = 5) -> None:
        self.tools = tools
        self.max_steps = max_steps
        self.history: List[Step] = []

    def _build_prompt(self, question: str) -> str:
        """拼接当前问题与历史观察，形成提示词。"""
        trace = "\n".join(
            f"Thought: {s.thought}\nAction: {s.action}\nObservation: {s.observation}"
            for s in self.history
        )
        return f"Question: {question}\n{trace}\n请继续。"

    def _parse(self, text: str) -> Step:
        """从模型输出中解析出 Thought/Action/Action Input。"""
        def grab(pattern: str) -> str:
            m = re.search(pattern, text, re.S)
            return m.group(1).strip() if m else ""
        return Step(
            thought=grab(r"Thought:\s*(.*?)(?=Action:|Final Answer:|$)"),
            action=grab(r"Action:\s*(.*?)(?=Action Input:|$)") or None,
            action_input=grab(r"Action Input:\s*(.*?)$"),
        )

    def run(self, question: str) -> str:
        """执行推理-行动循环，返回最终答案。"""
        for _ in range(self.max_steps):
            reply = call_llm(self._build_prompt(question))
            if "Final Answer:" in reply:
                return reply.split("Final Answer:", 1)[1].strip()
            step = self._parse(reply)
            if step.action and step.action in self.tools:
                args = json.loads(step.action_input) if step.action_input else {}
                step.observation = str(self.tools[step.action](**args))
            else:
                step.observation = f"未知工具: {step.action}"
            self.history.append(step)
        return "达到最大步数仍未得出答案"


if __name__ == "__main__":
    agent = ReActAgent(
        tools={"get_weather": lambda city: f"{city}: 晴, 22°C"},
        max_steps=3,
    )
    print(agent.run("北京天气如何？"))
    for i, s in enumerate(agent.history, 1):
        print(f"[{i}] {s.thought} -> {s.action} => {s.observation}")
