"""
agnet Loop 设计框架
Auto-generated module skeleton.
"""

"""Agent Loop 设计框架：可插拔的「思考-行动-观察」循环，日期 2026-12-04。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


def call_llm(prompt: str) -> str:
    """占位 LLM 调用接口，实际项目中替换为真实实现。"""
    return "DONE: 任务已完成" if "完成" in prompt else "THINK: 需要继续处理"


@dataclass
class Step:
    """循环中的单步记录。"""
    thought: str
    action: Optional[str] = None
    observation: Optional[str] = None


@dataclass
class AgentLoop:
    """Agent 主循环：反复生成思考、调用工具、记录观察，直到收敛。

    工具以 name -> callable 形式注册，LLM 输出需形如 'TOOL:<name>' 触发调用。
    """

    tools: Dict[str, Callable[[], str]] = field(default_factory=dict)
    max_rounds: int = 5
    history: List[Step] = field(default_factory=list)

    def register(self, name: str, fn: Callable[[], str]) -> None:
        """注册一个无参工具函数。"""
        self.tools[name] = fn

    def _parse(self, text: str) -> Step:
        """把 LLM 文本解析为一步；非 TOOL 前缀视为最终答案。"""
        if text.startswith("TOOL:"):
            return Step(thought=text, action=text[5:].strip())
        return Step(thought=text)

    def run(self, task: str) -> str:
        """执行循环并返回最终回答或最后一次观察。"""
        prompt = task
        for _ in range(self.max_rounds):
            step = self._parse(call_llm(prompt))
            if step.action is None:
                self.history.append(step)
                return step.thought
            fn = self.tools.get(step.action)
            step.observation = fn() if fn else f"未知工具: {step.action}"
            self.history.append(step)
            prompt += f"\n观察: {step.observation}"
        return self.history[-1].observation or "达到最大轮次"


if __name__ == "__main__":
    loop = AgentLoop()
    loop.register("search", lambda: "检索结果：3 条相关文档")
    print("最终输出:", loop.run("请完成数据检索任务"))
    for i, s in enumerate(loop.history, 1):
        print(f"[{i}] 思考={s.thought!r} 行动={s.action!r} 观察={s.observation!r}")
