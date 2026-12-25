"""
基于状态机（State Machine）的 Agent 工作流
Auto-generated module skeleton.
"""

# -*- coding: utf-8 -*-
"""基于状态机的 Agent 工作流模块（2026-12-25）。"""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Dict, List, Optional


class State(str, Enum):
    """工作流状态枚举。"""
    IDLE = "idle"
    PLAN = "plan"
    ACT = "act"
    REVIEW = "review"
    DONE = "done"
    FAILED = "failed"


@dataclass
class Context:
    """工作流上下文，保存任务与中间结果。"""
    task: str
    history: List[str] = field(default_factory=list)
    attempts: int = 0
    result: Optional[str] = None

    def log(self, note: str) -> None:
        self.history.append(note)


def llm_call(prompt: str) -> str:
    """占位 LLM 接口，真实环境中替换为模型调用。"""
    return f"[mock-llm] {prompt[:40]}"


Transition = Callable[[Context], State]


class AgentWorkflow:
    """状态机驱动的 Agent 工作流，按状态分派转换函数并记录轨迹。"""

    def __init__(self, max_attempts: int = 3) -> None:
        self.max_attempts = max_attempts
        self._handlers: Dict[State, Transition] = {
            State.IDLE: self._plan,
            State.PLAN: self._act,
            State.ACT: self._review,
            State.REVIEW: self._finish,
        }

    def _plan(self, ctx: Context) -> State:
        ctx.log(f"plan: {llm_call(ctx.task)}")
        return State.PLAN

    def _act(self, ctx: Context) -> State:
        ctx.attempts += 1
        ctx.log(f"act#{ctx.attempts}: {llm_call('do ' + ctx.task)}")
        return State.ACT

    def _review(self, ctx: Context) -> State:
        ok = ctx.attempts >= 2
        ctx.log(f"review: {'pass' if ok else 'retry'}")
        if ok:
            ctx.result = f"done after {ctx.attempts} attempts"
            return State.DONE
        return State.PLAN if ctx.attempts < self.max_attempts else State.FAILED

    def _finish(self, ctx: Context) -> State:
        return State.DONE

    def run(self, ctx: Context) -> State:
        """执行状态机直到进入终态 DONE 或 FAILED。"""
        state = State.IDLE
        while state not in (State.DONE, State.FAILED):
            state = self._handlers[state](ctx)
        ctx.log(f"end: {state.value}")
        return state


if __name__ == "__main__":
    ctx = Context(task="总结月度销售数据")
    final = AgentWorkflow().run(ctx)
    print("final:", final.value, "| result:", ctx.result)
    for line in ctx.history:
        print(" -", line)
