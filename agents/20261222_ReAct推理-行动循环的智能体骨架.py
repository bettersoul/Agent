"""
ReAct 推理-行动循环的智能体骨架
Auto-generated module skeleton.
"""

"""ReAct 推理-行动循环的智能体骨架。

日期: 2026-12-22
"""
from __future__ import annotations

import re
from typing import Callable, Dict, List, Optional

ActionFn = Callable[[str], str]


def call_llm(prompt: str) -> str:
    """占位 LLM 调用，返回 Thought/Action 格式的推理文本。"""
    return "Thought: 需要查询天气\nAction: weather:Beijing"


class ReActAgent:
    """ReAct 智能体：交替执行「思考-行动-观察」直到输出 Final Answer。

    Args:
        tools: 工具名到可执行函数的映射，函数接收字符串入参并返回字符串。
        llm: 生成推理文本的函数，默认使用占位 call_llm。
        max_steps: 最大循环步数，防止死循环。
    """

    THOUGHT_RE = re.compile(r"Thought:\s*(.+)")
    ACTION_RE = re.compile(r"Action:\s*(\w+)(?::\s*(.*))?$")
    FINAL_RE = re.compile(r"Final Answer:\s*(.+)")

    def __init__(self, tools: Optional[Dict[str, ActionFn]] = None,
                 llm: Callable[[str], str] = call_llm, max_steps: int = 5) -> None:
        self.tools: Dict[str, ActionFn] = tools or {}
        self.llm = llm
        self.max_steps = max_steps

    def _build_prompt(self, question: str, scratchpad: List[str]) -> str:
        """拼接历史观察记录，构造下一步的提示词。"""
        history = "\n".join(scratchpad)
        return f"Question: {question}\n{history}\n请给出下一步 Thought/Action 或 Final Answer。"

    def run(self, question: str) -> str:
        """执行推理-行动循环，返回最终答案或兜底提示。"""
        scratchpad: List[str] = []
        for _ in range(self.max_steps):
            raw = self.llm(self._build_prompt(question, scratchpad))
            thought_match = self.THOUGHT_RE.search(raw)
            if thought_match:
                scratchpad.append(f"Thought: {thought_match.group(1).strip()}")

            final_match = self.FINAL_RE.search(raw)
            if final_match:
                return final_match.group(1).strip()

            action_match = self.ACTION_RE.search(raw)
            if not action_match:
                scratchpad.append(f"Observation: 无法解析输出: {raw.strip()}")
                continue

            name, arg = action_match.group(1), (action_match.group(2) or "").strip()
            fn = self.tools.get(name)
            if fn is None:
                observation = f"未知工具 {name}"
            else:
                try:
                    observation = fn(arg)
                except Exception as exc:  # 工具异常不应中断循环
                    observation = f"工具 {name} 执行失败: {exc}"
            scratchpad.append(f"Action: {name}:{arg}")
            scratchpad.append(f"Observation: {observation}")
        return "未在最大步数内得到最终答案"


if __name__ == "__main__":
    demo_tools: Dict[str, ActionFn] = {"weather": lambda city: f"{city} 晴, 22℃"}
    agent = ReActAgent(tools=demo_tools)
    print(agent.run("北京今天天气如何？"))
