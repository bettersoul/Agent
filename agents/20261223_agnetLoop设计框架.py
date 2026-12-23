"""
agnet Loop 设计框架
Auto-generated module skeleton.
"""

"""Agent Loop 设计框架：可插拔的感知-决策-执行循环。"""

from typing import Callable, Dict, List, Optional


class AgentLoop:
    """一个最小可用的 Agent 循环框架。

    通过注册工具与钩子，实现「观察 -> 决策 -> 执行」的可扩展循环。
    """

    def __init__(self, name: str, max_steps: int = 5) -> None:
        self.name = name
        self.max_steps = max_steps
        self.tools: Dict[str, Callable[[str], str]] = {}
        self.history: List[str] = []

    def register_tool(self, name: str, func: Callable[[str], str]) -> None:
        """注册一个工具函数，签名接收字符串并返回字符串。"""
        self.tools[name] = func

    def think(self, observation: str) -> str:
        """决策占位函数：返回要调用的工具名，空字符串表示结束。"""
        return "echo" if observation and "echo" in self.tools else ""

    def act(self, tool: str, payload: str) -> str:
        """执行指定工具并记录到历史。"""
        if tool not in self.tools:
            raise KeyError(f"未知工具: {tool}")
        result = self.tools[tool](payload)
        self.history.append(f"{tool}:{result}")
        return result

    def run(self, task: str) -> List[str]:
        """驱动循环，直到决策为空或达到最大步数。"""
        observation = task
        for _ in range(self.max_steps):
            tool = self.think(observation)
            if not tool:
                break
            observation = self.act(tool, observation)
        return self.history


def llm_placeholder(prompt: str) -> str:
    """LLM 调用占位函数。"""
    return f"[LLM]{prompt}"


if __name__ == "__main__":
    agent = AgentLoop("demo", max_steps=3)
    agent.register_tool("echo", lambda s: s.upper())
    agent.register_tool("llm", llm_placeholder)
    print("结果:", agent.run("echo hello"))
