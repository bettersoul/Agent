"""
agnet Loop 设计框架
Auto-generated module skeleton.
"""

"""Agent Loop 设计框架：以状态机驱动的轻量 Agent 执行循环。

日期标记: 2026-12-11
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Dict, List, Optional

# LLM 调用占位函数（由真实实现替换）
def llm_call(prompt: str) -> str:
    """模拟 LLM 调用，返回思考文本。"""
    return f"[模拟推理] 处理: {prompt}"


class LoopPhase(Enum):
    """Agent 循环阶段。"""
    PERCEIVE = "perceive"
    PLAN = "plan"
    ACT = "act"
    OBSERVE = "observe"
    DONE = "done"


@dataclass
class AgentState:
    """Agent 运行状态容器。"""
    task: str
    history: List[str] = field(default_factory=list)
    step: int = 0
    phase: LoopPhase = LoopPhase.PERCEIVE


class AgentLoop:
    """Agent Loop 设计框架核心类。

    通过可插拔的各阶段处理器实现 perceive -> plan -> act -> observe 循环，
    直到处理器返回 done 或达到最大步数。每个阶段回调签名为
    ``Callable[[AgentState], str]``，返回字符串记入历史。
    """

    def __init__(self, max_steps: int = 5) -> None:
        self.max_steps = max_steps
        self.handlers: Dict[LoopPhase, Callable[[AgentState], str]] = {}

    def register(self, phase: LoopPhase, handler: Callable[[AgentState], str]) -> "AgentLoop":
        """注册某阶段的处理器，返回自身以支持链式调用。"""
        self.handlers[phase] = handler
        return self

    def _run_phase(self, state: AgentState, phase: LoopPhase) -> bool:
        """执行单个阶段；返回 True 表示循环应终止。"""
        handler = self.handlers.get(phase)
        if handler is None:
            return False
        result = handler(state)
        state.history.append(f"{phase.value}: {result}")
        return result.strip().lower() == "done"

    def run(self, task: str) -> AgentState:
        """运行完整 Agent 循环并返回最终状态。"""
        state = AgentState(task=task)
        order = [LoopPhase.PERCEIVE, LoopPhase.PLAN, LoopPhase.ACT, LoopPhase.OBSERVE]
        while state.step < self.max_steps and state.phase != LoopPhase.DONE:
            state.step += 1
            for phase in order:
                state.phase = phase
                if self._run_phase(state, phase):
                    state.phase = LoopPhase.DONE
                    break
            if state.phase != LoopPhase.DONE:
                state.phase = LoopPhase.PERCEIVE
        return state


if __name__ == "__main__":
    loop = AgentLoop(max_steps=3)
    loop.register(LoopPhase.PERCEIVE, lambda s: f"理解任务: {s.task}")
    loop.register(LoopPhase.PLAN, lambda s: llm_call(f"规划第 {s.step} 步"))
    loop.register(LoopPhase.ACT, lambda s: "执行动作")
    loop.register(LoopPhase.OBSERVE,
                  lambda s: "done" if s.step >= 2 else "继续观察")
    final = loop.run("编写 Agent Loop 示例")
    for line in final.history:
        print(line)
    print(f"最终阶段: {final.phase.value}, 步数: {final.step}")
