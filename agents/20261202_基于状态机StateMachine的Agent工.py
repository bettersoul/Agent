"""
基于状态机（State Machine）的 Agent 工作流
Auto-generated module skeleton.
"""

"""基于状态机的 Agent 工作流模块。日期标记: 2026-12-02"""

from __future__ import annotations

from enum import Enum, auto
from typing import Callable, Dict, List, Optional


class AgentState(Enum):
    """Agent 工作流状态。"""
    IDLE = auto()
    PLANNING = auto()
    TOOL_CALL = auto()
    RESPONDING = auto()
    DONE = auto()
    FAILED = auto()


def _fake_llm(prompt: str) -> str:
    """占位的 LLM 调用，返回固定响应。"""
    return f"LLM 响应: {prompt[:40]}"


class StateMachineAgent:
    """基于状态机的 Agent，按规划 -> 工具调用 -> 响应推进流程。"""

    TRANSITIONS: Dict[AgentState, AgentState] = {
        AgentState.IDLE: AgentState.PLANNING,
        AgentState.PLANNING: AgentState.TOOL_CALL,
        AgentState.TOOL_CALL: AgentState.RESPONDING,
        AgentState.RESPONDING: AgentState.DONE,
    }

    def __init__(self, tools: Optional[Dict[str, Callable[[str], str]]] = None) -> None:
        self.state: AgentState = AgentState.IDLE
        self.tools: Dict[str, Callable[[str], str]] = tools or {
            "echo": lambda x: f"echo({x})",
        }
        self.history: List[AgentState] = [self.state]

    def _transition(self, nxt: AgentState) -> None:
        """执行状态转换并记录历史。"""
        self.state = nxt
        self.history.append(nxt)

    def run(self, task: str, tool_name: str = "echo") -> str:
        """驱动状态机完成一次任务，返回最终响应文本。"""
        try:
            self._transition(self.TRANSITIONS[self.state])  # IDLE -> PLANNING
            plan = _fake_llm(f"规划任务: {task}")

            self._transition(self.TRANSITIONS[self.state])  # PLANNING -> TOOL_CALL
            tool = self.tools.get(tool_name)
            if tool is None:
                raise KeyError(f"未知工具: {tool_name}")
            tool_result = tool(task)

            self._transition(self.TRANSITIONS[self.state])  # TOOL_CALL -> RESPONDING
            answer = _fake_llm(f"{plan} | {tool_result}")

            self._transition(self.TRANSITIONS[self.state])  # RESPONDING -> DONE
            return answer
        except Exception:
            self._transition(AgentState.FAILED)
            raise


if __name__ == "__main__":
    agent = StateMachineAgent()
    print(agent.run("统计文件行数"))
    print("状态历史:", [s.name for s in agent.history])
