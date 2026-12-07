"""
ReAct 推理-行动循环的智能体骨架
Auto-generated module skeleton.
"""

"""ReAct 推理-行动循环智能体骨架。日期：2026-12-08。"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

# 占位 LLM 调用：真实项目中替换为模型接口
def _fake_llm(prompt: str) -> str:
    if "final" not in prompt.lower():
        return "Thought: 需要查询当前时间。\nAction: get_time\nAction Input: now"
    return "Thought: 已获得信息。\nFinal Answer: 已完成任务。"


@dataclass
class Step:
    """单步记录。"""
    thought: str
    action: str = ""
    action_input: str = ""
    observation: str = ""
    final: str = ""


class ReActAgent:
    """ReAct 推理-行动循环智能体：思考→行动→观察，直至产出最终答案。"""

    def __init__(self, llm: Callable[[str], str], tools: Dict[str, Callable[[str], str]],
                 max_steps: int = 5) -> None:
        self.llm = llm
        self.tools = tools
        self.max_steps = max_steps

    def _parse(self, text: str) -> Step:
        """从模型输出中解析 Thought/Action/Final Answer。"""
        def grab(key: str) -> str:
            m = re.search(rf"{key}\s*:\s*(.+)", text)
            return m.group(1).strip() if m else ""
        return Step(thought=grab("Thought"), action=grab("Action"),
                    action_input=grab("Action Input"),
                    final=grab("Final Answer"))

    def run(self, question: str) -> str:
        """执行 ReAct 循环并返回最终答案。"""
        history: List[str] = [f"Question: {question}"]
        for _ in range(self.max_steps):
            step = self._parse(self.llm("\n".join(history)))
            if step.final:
                return step.final
            tool = self.tools.get(step.action)
            if tool is None:
                step.observation = f"未知工具: {step.action}"
            else:
                try:
                    step.observation = tool(step.action_input)
                except Exception as exc:  # 工具异常转为观察
                    step.observation = f"工具错误: {exc}"
            history.append(f"Thought: {step.thought}")
            history.append(f"Action: {step.action}\nAction Input: {step.action_input}")
            history.append(f"Observation: {step.observation}")
        return "达到最大步数仍未得到最终答案。"


def get_time(_: str) -> str:
    """示例工具：返回固定时间字符串。"""
    return "2026-12-08T00:00:00Z"


if __name__ == '__main__':
    agent = ReActAgent(llm=_fake_llm, tools={"get_time": get_time})
    print(agent.run("现在是什么时间？"))
