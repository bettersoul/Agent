"""
ReAct 推理-行动循环的智能体骨架
Auto-generated module skeleton.
"""

"""ReAct 推理-行动循环的智能体骨架。日期标记：2026-12-15。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


def llm_call(prompt: str) -> str:
    """占位 LLM 调用接口，实际实现应替换为真实模型请求。"""
    # 返回形如 "Thought: ...\\nAction: tool\\nAction Input: ..." 的文本
    return "Thought: 需要查询天气。\nAction: weather\nAction Input: 北京\nFinal Answer: 晴，25度"


@dataclass
class Step:
    """一次 ReAct 迭代产生的结构化轨迹记录。"""
    thought: str
    action: Optional[str] = None
    action_input: Optional[str] = None
    observation: Optional[str] = None


class ReActAgent:
    """ReAct 智能体骨架：循环执行 思考-行动-观察 直到产出最终答案。"""

    def __init__(self, tools: Dict[str, Callable[[str], str]], max_steps: int = 5) -> None:
        self.tools: Dict[str, Callable[[str], str]] = tools
        self.max_steps: int = max_steps
        self.history: List[Step] = []
        self.scratchpad: str = ""

    def _build_prompt(self, question: str) -> str:
        """将历史轨迹拼接为推理提示。"""
        return f"Question: {question}\n{self.scratchpad}"

    def _parse(self, raw: str) -> Step:
        """解析模型输出为 Step，兼容缺失字段。"""
        fields: Dict[str, str] = {}
        for line in raw.splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                fields[k.strip()] = v.strip()
        return Step(
            thought=fields.get("Thought", ""),
            action=fields.get("Action"),
            action_input=fields.get("Action Input"),
            observation=fields.get("Final Answer"),
        )

    def run(self, question: str) -> str:
        """执行完整的 ReAct 循环并返回最终答案。"""
        for _ in range(self.max_steps):
            raw = llm_call(self._build_prompt(question))
            step = self._parse(raw)
            self.history.append(step)
            if step.observation and not step.action:
                return step.observation
            if step.action and step.action in self.tools:
                obs = self.tools[step.action](step.action_input or "")
                step.observation = obs
                self.scratchpad += (
                    f"Thought: {step.thought}\nAction: {step.action}\n"
                    f"Action Input: {step.action_input}\nObservation: {obs}\n"
                )
            else:
                break
        return "未能得出最终答案。"


if __name__ == "__main__":
    demo_tools: Dict[str, Callable[[str], str]] = {
        "weather": lambda city: f"{city}今天晴，25度。",
    }
    agent = ReActAgent(tools=demo_tools, max_steps=3)
    answer = agent.run("北京今天天气如何？")
    print("最终答案:", answer)
    for i, s in enumerate(agent.history, 1):
        print(f"Step {i}: thought={s.thought!r}, action={s.action}, obs={s.observation!r}")
