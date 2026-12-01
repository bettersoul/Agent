"""
基于状态机（State Machine）的 Agent 工作流
Auto-generated module skeleton.
"""

"""基于状态机的 Agent 工作流模块 (2026-12-01)。"""
from __future__ import annotations

from enum import Enum, auto
from typing import Callable, Dict, List, Optional


class State(Enum):
    """Agent 工作流状态。"""
    PLANNING = auto()
    TOOL_CALL = auto()
    OBSERVING = auto()
    DONE = auto()
    FAILED = auto()


def mock_llm(prompt: str) -> str:
    """LLM 调用占位函数。"""
    return f"[mock] {prompt[:30]}"


class Workflow:
    """基于状态机的 Agent 工作流，驱动 规划→调用→观察 循环。"""

    def __init__(self, max_steps: int = 3) -> None:
        self.state: State = State.PLANNING
        self.max_steps: int = max_steps
        self.steps: int = 0
        self.history: List[str] = []
        self._transitions: Dict[State, Callable[[], State]] = {
            State.PLANNING: self._plan,
            State.TOOL_CALL: self._call_tool,
            State.OBSERVING: self._observe,
        }

    def _plan(self) -> State:
        self.history.append(mock_llm("plan next action"))
        return State.TOOL_CALL

    def _call_tool(self) -> State:
        self.history.append("tool: search(query)")
        return State.OBSERVING

    def _observe(self) -> State:
        self.history.append("observe: result received")
        self.steps += 1
        return State.DONE if self.steps >= self.max_steps else State.PLANNING

    def run(self) -> State:
        """执行状态机直到终止状态。"""
        while self.state not in (State.DONE, State.FAILED):
            handler: Optional[Callable[[], State]] = self._transitions.get(self.state)
            if handler is None:
                self.state = State.FAILED
                break
            try:
                self.state = handler()
            except Exception as exc:  # 状态处理异常时进入失败态
                self.history.append(f"error: {exc}")
                self.state = State.FAILED
        return self.state


if __name__ == '__main__':
    wf = Workflow(max_steps=2)
    final = wf.run()
    print("final state:", final.name)
    print("history:", *wf.history, sep="\n  ")
