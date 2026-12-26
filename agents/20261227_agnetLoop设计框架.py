"""
agnet Loop 设计框架
Auto-generated module skeleton.
"""

"""Agent Loop design framework — 2026-12-27."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

ToolFn = Callable[[Dict[str, Any]], Any]


@dataclass
class Step:
    """单步执行记录，保存思考、动作与观察结果。"""
    thought: str
    action: Optional[str] = None
    args: Dict[str, Any] = field(default_factory=dict)
    observation: Any = None


class AgentLoop:
    """最小可用的 Agent 循环框架：思考 -> 调用工具 -> 观察 -> 直到可终止。"""

    def __init__(
        self,
        think: Callable[[List[Step], str], Dict[str, Any]],
        tools: Optional[Dict[str, ToolFn]] = None,
        max_steps: int = 8,
    ) -> None:
        self.think = think            # 返回 {"thought": str, "action": str|None, "args": dict}
        self.tools: Dict[str, ToolFn] = tools or {}
        self.max_steps = max_steps
        self.history: List[Step] = []

    def register(self, name: str, fn: ToolFn) -> "AgentLoop":
        """注册一个可被调用的工具函数。"""
        self.tools[name] = fn
        return self

    def run(self, goal: str) -> List[Step]:
        """执行循环，行动为空或达到步数上限时结束，返回完整历史。"""
        self.history = []
        for _ in range(self.max_steps):
            plan = self.think(self.history, goal)
            step = Step(thought=plan.get("thought", ""), action=plan.get("action"),
                        args=plan.get("args", {}))
            if step.action:
                fn = self.tools.get(step.action)
                step.observation = fn(step.args) if fn else f"unknown tool: {step.action}"
            self.history.append(step)
            if not step.action:
                break
        return self.history


def fake_llm(history: List[Step], goal: str) -> Dict[str, Any]:
    """占位 LLM 调用：无历史则先查询，拿到结果后给出最终回答。"""
    if not history:
        return {"thought": "需要先查询数据", "action": "search", "args": {"q": goal}}
    last = history[-1].observation
    return {"thought": f"已获得 {last!r}，可以作答", "action": None, "args": {}}


if __name__ == "__main__":
    loop = AgentLoop(fake_llm).register("search", lambda a: f"result for {a['q']}")
    for i, s in enumerate(loop.run("agent loop design"), 1):
        print(f"[{i}] thought={s.thought!r} action={s.action} obs={s.observation!r}")
