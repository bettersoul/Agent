"""
agnet Loop 设计框架
Auto-generated module skeleton.
"""

"""Agent Loop 设计框架：以“感知-思考-行动”循环驱动的轻量 Agent 内核。

日期标记：2026-12-09
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


def llm_placeholder(prompt: str, context: Dict[str, Any]) -> str:
    """占位 LLM 接口：真实实现中应调用模型服务。"""
    return f"[LLM] 针对输入「{prompt}」的思考结果"


@dataclass
class Step:
    """单次循环步骤记录。"""

    index: int
    thought: str
    action: Optional[str] = None
    observation: Optional[str] = None


class AgentLoop:
    """Agent 主循环。

    每次迭代执行：思考(think) -> 行动(act) -> 观察(observe)。
    工具通过 register_tool 注册，由 think 返回的动作名触发。
    """

    def __init__(
        self,
        name: str,
        max_steps: int = 5,
        thinker: Callable[[str, Dict[str, Any]], str] = llm_placeholder,
    ) -> None:
        self.name: str = name
        self.max_steps: int = max_steps
        self.thinker = thinker
        self._tools: Dict[str, Callable[[str], str]] = {}
        self.history: List[Step] = []

    def register_tool(self, name: str, fn: Callable[[str], str]) -> None:
        """注册一个工具函数，接受单字符串参数并返回字符串。"""
        self._tools[name] = fn

    def _think(self, task: str) -> str:
        """调用思考器，返回思考结果（同时隐含动作解析）。"""
        return self.thinker(task, {"history": [s.thought for s in self.history]})

    def _act(self, thought: str) -> Optional[str]:
        """从思考结果中解析动作名，若存在已注册工具则执行。"""
        for tool_name, tool_fn in self._tools.items():
            if tool_name in thought:
                return tool_fn(thought)
        return None

    def run(self, task: str) -> List[Step]:
        """运行循环直至达到最大步数或任务完成标记出现。"""
        for i in range(self.max_steps):
            thought = self._think(task)
            action = self._act(thought)
            step = Step(index=i, thought=thought, action=action)
            self.history.append(step)
            if "完成" in thought or "done" in thought.lower():
                break
            time.sleep(0)
        return self.history


if __name__ == "__main__":

    def echo_tool(payload: str) -> str:
        return f"已执行 echo: {payload[:20]}"

    def calc_tool(payload: str) -> str:
        return "计算结果: 42"

    agent = AgentLoop(name="demo-agent", max_steps=3)
    agent.register_tool("echo", echo_tool)
    agent.register_tool("calc", calc_tool)
    steps = agent.run("请使用 calc 工具计算并完成任务")

    for s in steps:
        print(f"Step {s.index}: thought={s.thought!r} action={s.action!r}")
