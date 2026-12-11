"""
agnet Loop 设计框架
Auto-generated module skeleton.
"""

"""Agent Loop 设计框架（2026-12-11）。

提供精简的 Agent 循环骨架：Thought -> Action -> Observation 反复，
直到模型给出终止信号或达到最大步数。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Protocol


class LLM(Protocol):
    """LLM 接口占位：接收消息列表，返回文本。"""

    def __call__(self, messages: list[dict[str, str]]) -> str: ...


def dummy_llm(messages: list[dict[str, str]]) -> str:
    """占位 LLM：模拟思考与动作输出。"""
    step = sum(1 for m in messages if m["role"] == "assistant")
    if step >= 2:
        return "FINAL: 已完成分析。"
    return f"THOUGHT: 第{step + 1}步推理\nACTION: echo(step={step + 1})"


@dataclass
class AgentLoop:
    """Agent 主循环：驱动 LLM 进行思考、调用工具并累积观察。

    属性:
        llm: 语言模型调用函数。
        tools: 工具名到可调用对象的映射。
        max_steps: 最大循环步数，防止无限循环。
        history: 对话轨迹，格式为 role/content 字典列表。
    """

    llm: LLM
    tools: dict[str, Callable[..., str]] = field(default_factory=dict)
    max_steps: int = 5
    history: list[dict[str, str]] = field(default_factory=list)

    def _parse(self, text: str) -> tuple[str | None, str | None]:
        """解析模型输出，返回 (thought, action)。"""
        thought = action = None
        for line in text.splitlines():
            line = line.strip()
            if line.startswith("THOUGHT:"):
                thought = line[len("THOUGHT:"):].strip()
            elif line.startswith("ACTION:"):
                action = line[len("ACTION:"):].strip()
        return thought, action

    def _run_action(self, action: str) -> str:
        """执行工具动作并返回观察结果。"""
        name, _, arg = action.partition("(")
        name = name.strip()
        arg = arg.rstrip(")")
        fn = self.tools.get(name)
        if fn is None:
            return f"ERROR: 未知工具 {name}"
        try:
            return fn(arg)
        except Exception as exc:  # noqa: BLE001
            return f"ERROR: {exc}"

    def run(self, task: str) -> str:
        """执行循环，返回最终答案。"""
        self.history = [{"role": "user", "content": task}]
        for _ in range(self.max_steps):
            output = self.llm(self.history)
            self.history.append({"role": "assistant", "content": output})
            if output.startswith("FINAL:"):
                return output[len("FINAL:"):].strip()
            _, action = self._parse(output)
            if action:
                observation = self._run_action(action)
                self.history.append({"role": "tool", "content": observation})
        return "达到最大步数仍未完成。"


if __name__ == "__main__":
    loop = AgentLoop(
        llm=dummy_llm,
        tools={"echo": lambda arg: f"OBSERVATION: 收到 {arg}"},
    )
    print(loop.run("演示一次简单的 Agent 循环"))
