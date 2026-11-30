"""
ReAct 推理-行动循环的智能体骨架
Auto-generated module skeleton.
"""

import re
from typing import Callable, Dict, List, Optional


def llm_complete(prompt: str) -> str:
    """占位 LLM 调用：返回模拟的推理文本。"""
    return "Thought: 需要查询工具\nAction: echo[hello]\n"


class ReActAgent:
    """极简 ReAct 推理-行动循环智能体骨架。

    每轮从模型输出中解析 Thought/Action，执行工具并回填 Observation，
    直到模型给出 Final Answer 或达到最大步数。
    """

    def __init__(self, llm: Callable[[str], str], max_steps: int = 5) -> None:
        self.llm = llm
        self.max_steps = max_steps
        self.tools: Dict[str, Callable[[str], str]] = {}
        self.trace: List[str] = []

    def register_tool(self, name: str, fn: Callable[[str], str]) -> None:
        """注册工具函数，名称用于 Action 解析。"""
        self.tools[name] = fn

    def _parse(self, text: str) -> tuple[Optional[str], Optional[str], Optional[str]]:
        """从文本中提取 (thought, action_name, action_arg)。"""
        thought = re.search(r"Thought:\s*(.*)", text)
        action = re.search(r"Action:\s*(\w+)\[(.*?)\]", text)
        final = re.search(r"Final Answer:\s*(.*)", text)
        if final:
            return (thought.group(1) if thought else None, None, final.group(1))
        if action:
            return (thought.group(1) if thought else None, action.group(1), action.group(2))
        return (thought.group(1) if thought else None, None, None)

    def run(self, question: str) -> str:
        """执行 ReAct 循环并返回最终答案。"""
        context = f"Question: {question}\n"
        for step in range(self.max_steps):
            output = self.llm(context)
            thought, name, arg = self._parse(output)
            self.trace.append(f"[{step}] {output.strip()}")
            if name is None and arg is not None and "Final Answer" in output:
                return arg
            if name is None or name not in self.tools:
                context += "Observation: 未知或不支持的动作，请重试。\n"
                continue
            observation = self.tools[name](arg or "")
            context += f"Observation: {observation}\n"
        return "未能得出最终答案。"


if __name__ == '__main__':
    agent = ReActAgent(llm_complete)
    agent.register_tool("echo", lambda x: f"echoed: {x}")
    print(agent.run("请演示工具调用"))
    print("\n".join(agent.trace))
