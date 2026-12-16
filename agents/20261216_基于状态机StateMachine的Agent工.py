"""
基于状态机（State Machine）的 Agent 工作流
Auto-generated module skeleton.
"""

"""基于状态机的 Agent 工作流（2026-12-16）。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


def call_llm(prompt: str) -> str:
    """LLM 调用占位函数，实际项目替换为真实 SDK。"""
    return f"[llm:{prompt[:20]}]"


@dataclass
class WorkflowContext:
    """工作流共享上下文，随状态迁移传递。"""
    task: str
    history: List[str] = field(default_factory=list)
    result: Optional[str] = None
    retries: int = 0


class StateMachineAgent:
    """基于状态机的 Agent 工作流引擎。

    状态迁移表为 {状态: (处理函数, 下一状态)}，处理函数接收上下文并返回
    可选的下一状态覆盖值（返回 None 则沿用表中默认下一状态）。
    """

    def __init__(self, handlers: Dict[str, tuple[Callable[[WorkflowContext], Optional[str]], str]],
                 start: str) -> None:
        self.handlers = handlers
        self.start = start

    def run(self, ctx: WorkflowContext, max_steps: int = 20) -> WorkflowContext:
        """从起始状态驱动工作流直至终态。"""
        state = self.start
        for _ in range(max_steps):
            if state not in self.handlers:
                raise KeyError(f"未知状态: {state}")
            fn, nxt = self.handlers[state]
            override = fn(ctx)
            state = override if override is not None else nxt
            if state == "DONE":
                break
        return ctx


def _plan(ctx: WorkflowContext) -> Optional[str]:
    ctx.history.append("plan")
    ctx.result = call_llm(f"plan:{ctx.task}")
    return None


def _execute(ctx: WorkflowContext) -> Optional[str]:
    ctx.history.append("execute")
    if "error" in ctx.task and ctx.retries < 2:
        ctx.retries += 1
        ctx.result = call_llm(f"retry:{ctx.retries}")
        return None
    ctx.result = call_llm(f"exec:{ctx.task}")
    return None


HANDLERS = {
    "PLAN": (_plan, "EXECUTE"),
    "EXECUTE": (_execute, "DONE"),
}

if __name__ == "__main__":
    agent = StateMachineAgent(HANDLERS, start="PLAN")
    ctx = WorkflowContext(task="summarize report")
    out = agent.run(ctx)
    print("history:", out.history)
    print("result:", out.result)
