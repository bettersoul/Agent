"""
基于状态机（State Machine）的 Agent 工作流
Auto-generated module skeleton.
"""

"""基于状态机的 Agent 工作流模块。日期：2026-12-11"""
from __future__ import annotations
from enum import Enum, auto
from typing import Callable, Dict, List, Any


class State(Enum):
    """Agent 可处于的工作状态。"""
    IDLE = auto()
    THINKING = auto()
    ACTING = auto()
    DONE = auto()
    FAILED = auto()


class AgentStateMachine:
    """一个精简的 Agent 状态机，按状态转移表驱动执行。"""

    def __init__(self, handlers: Dict[State, Callable[[str], str]]) -> None:
        self.handlers = handlers
        self.state: State = State.IDLE
        self.log: List[str] = []
        # 状态转移表：当前状态 -> 下一状态
        self.transitions: Dict[State, State] = {
            State.IDLE: State.THINKING,
            State.THINKING: State.ACTING,
            State.ACTING: State.DONE,
        }

    def step(self, payload: str) -> None:
        """执行当前状态的处理器并按转移表跳转。"""
        handler = self.handlers.get(self.state)
        if handler is None:
            self.log.append(f"{self.state.name}: 无处理器")
            return
        try:
            result = handler(payload)
            self.log.append(f"{self.state.name} -> {result}")
        except Exception as exc:  # 处理器异常则进入失败态
            self.log.append(f"{self.state.name}: 错误 {exc}")
            self.state = State.FAILED
            return
        self.state = self.transitions.get(self.state, State.DONE)

    def run(self, payload: str, max_steps: int = 10) -> State:
        """循环驱动，直到 DONE / FAILED 或达到步数上限。"""
        for _ in range(max_steps):
            if self.state in (State.DONE, State.FAILED):
                break
            self.step(payload)
        return self.state


def _think(p: str) -> str:
    return f"分析任务: {p}"


def _act(p: str) -> str:
    return f"执行工具: {p}"


if __name__ == '__main__':
    sm = AgentStateMachine({
        State.IDLE: lambda p: "接收任务",
        State.THINKING: _think,
        State.ACTING: _act,
    })
    final = sm.run("查询天气")
    print("\n".join(sm.log))
    print("最终状态:", final.name)
