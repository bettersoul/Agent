"""
agnet Loop 设计框架
Auto-generated module skeleton.
"""

"""Agent Loop 设计框架 —— 最小可运行原型 (2026-12-23)。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Protocol


class LLMClient(Protocol):
    """LLM 调用接口，具体实现由外部提供。"""
    def chat(self, messages: List[Dict[str, str]]) -> str: ...


@dataclass
class Tool:
    """可被 Agent 调用的工具。"""
    name: str
    func: Callable[[str], str]
    description: str = ""


@dataclass
class StepResult:
    """单步执行结果。"""
    thought: str
    action: Optional[str] = None
    observation: Optional[str] = None


class AgentLoop:
    """Agent 主循环：思考 -> 行动 -> 观察，直到给出最终答案或达到上限。

    设计要点：
      1. 依赖注入 LLM 与工具注册表，便于测试与替换；
      2. 循环上限可配置，避免死循环；
      3. 每一步都记录上下文消息，供后续推理使用。
    """

    def __init__(self, llm: LLMClient, tools: List[Tool], max_steps: int = 5) -> None:
        self.llm = llm
        self.max_steps = max_steps
        self.tools: Dict[str, Tool] = {t.name: t for t in tools}
        self.messages: List[Dict[str, str]] = []

    def _parse(self, text: str) -> tuple[str, Optional[str], Optional[str]]:
        """解析 LLM 输出，约定格式为 'THOUGHT|ACTION|ARG'。"""
        parts = [p.strip() for p in text.split("|")]
        thought = parts[0] if parts else ""
        action = parts[1] if len(parts) > 1 and parts[1] else None
        arg = parts[2] if len(parts) > 2 and parts[2] else None
        return thought, action, arg

    def run(self, task: str) -> str:
        """执行任务，返回最终答案。"""
        self.messages = [{"role": "user", "content": task}]
        for _ in range(self.max_steps):
            raw = self.llm.chat(self.messages)
            thought, action, arg = self._parse(raw)
            if action is None:
                return thought
            tool = self.tools.get(action)
            if tool is None:
                obs = f"未知工具: {action}"
            else:
                try:
                    obs = tool.func(arg or "")
                except Exception as exc:  # noqa: BLE001
                    obs = f"工具执行失败: {exc}"
            self.messages.append({"role": "assistant", "content": raw})
            self.messages.append({"role": "tool", "content": obs})
        return "达到最大步数，未能得出结论"


class _DemoLLM:
    """占位 LLM：按预设脚本返回，用于演示。"""
    def __init__(self, script: List[str]) -> None:
        self.script = script
        self.i = 0

    def chat(self, messages: List[Dict[str, str]]) -> str:
        out = self.script[self.i % len(self.script)]
        self.i += 1
        return out


if __name__ == "__main__":
    calc = Tool("calc", lambda s: str(eval(s)), "计算表达式")
    llm = _DemoLLM(["需要计算|calc|2+3", "结果是 5"])
    agent = AgentLoop(llm, [calc], max_steps=3)
    print(agent.run("2+3 等于多少？"))
