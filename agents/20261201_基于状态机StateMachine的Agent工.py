"""
基于状态机（State Machine）的 Agent 工作流
Auto-generated module skeleton.
"""

"""基于状态机的 Agent 工作流模块。

日期标记: 2026-12-01
说明: 通过显式状态转移驱动 Agent 的各阶段（规划 -> 调用 LLM -> 执行工具 -> 结束），
      每个状态对应一个处理函数，便于扩展与测试。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Dict, List, Optional


def call_llm(prompt: str) -> str:
    """LLM 调用占位函数，实际项目中替换为真实实现。"""
    return f"[LLM 回应] {prompt}"


class State(Enum):
    """Agent 工作流的有限状态集合。"""

    PLANNING = "planning"
    THINKING = "thinking"
    ACTING = "acting"
    DONE = "done"
    FAILED = "failed"


@dataclass
class AgentContext:
    """在工作流各状态间流转的上下文数据。"""

    task: str
    history: List[str] = field(default_factory=list)
    max_steps: int = 3
    steps: int = 0


class AgentStateMachine:
    """基于状态机驱动的 Agent 工作流核心类。

    每个状态绑定一个处理函数，处理函数返回下一个状态，从而实现可控流转。
    """

    def __init__(self, context: AgentContext) -> None:
        self.context = context
        self.state: State = State.PLANNING
        self._handlers: Dict[State, Callable[[AgentContext], State]] = {
            State.PLANNING: self._plan,
            State.THINKING: self._think,
            State.ACTING: self._act,
        }

    # ---- 各状态处理函数 ----
    def _plan(self, ctx: AgentContext) -> State:
        ctx.history.append(f"规划任务: {ctx.task}")
        return State.THINKING

    def _think(self, ctx: AgentContext) -> State:
        reply = call_llm(ctx.task)
        ctx.history.append(f"思考: {reply}")
        return State.ACTING

    def _act(self, ctx: AgentContext) -> State:
        ctx.steps += 1
        ctx.history.append(f"执行第 {ctx.steps} 步")
        if ctx.steps >= ctx.max_steps:
            return State.DONE
        return State.THINKING

    def run(self) -> List[str]:
        """驱动状态机直到进入终止状态，返回执行历史。"""
        while self.state not in (State.DONE, State.FAILED):
            handler: Optional[Callable[[AgentContext], State]] = self._handlers.get(
                self.state
            )
            if handler is None:
                self.state = State.FAILED
                self.context.history.append(f"未知状态: {self.state}")
                break
            self.state = handler(self.context)
        return self.context.history


if __name__ == "__main__":
    ctx = AgentContext(task="查询天气并给出穿衣建议", max_steps=2)
    machine = AgentStateMachine(ctx)
    for line in machine.run():
        print(line)
    print("最终状态:", machine.state.value)
