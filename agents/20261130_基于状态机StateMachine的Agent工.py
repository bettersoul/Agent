"""
基于状态机（State Machine）的 Agent 工作流
Auto-generated module skeleton.
"""

"""基于状态机的 Agent 工作流（2026-11-30）。

用一个轻量状态机驱动 Agent 的思考-调用工具-总结流程，
状态流转与副作用分离，便于测试和扩展。
"""

from __future__ import annotations

from enum import Enum
from typing import Callable, Dict, List, Optional


def call_llm(prompt: str) -> str:
    """占位的 LLM 调用接口。"""
    return f"[LLM 响应] {prompt}"


class AgentState(Enum):
    """Agent 工作流的状态枚举。"""

    THINKING = "thinking"
    TOOL_CALLING = "tool_calling"
    ANSWERING = "answering"
    DONE = "done"
    FAILED = "failed"


Transition = Callable[["AgentWorkflow"], AgentState]


class AgentWorkflow:
    """基于状态机的 Agent 工作流。

    每个状态绑定一个处理函数，处理函数返回下一个状态，
    由 run() 驱动循环直到进入 DONE 或 FAILED 终态。
    """

    def __init__(self, task: str, max_steps: int = 8) -> None:
        self.task: str = task
        self.max_steps: int = max_steps
        self.history: List[str] = []
        self.state: AgentState = AgentState.THINKING
        self.handlers: Dict[AgentState, Transition] = {
            AgentState.THINKING: self._think,
            AgentState.TOOL_CALLING: self._call_tool,
            AgentState.ANSWERING: self._answer,
        }

    def _think(self) -> AgentState:
        """思考阶段：解析任务并决定是否调用工具。"""
        note = call_llm(f"分析任务: {self.task}")
        self.history.append(note)
        need_tool = "计算" in self.task or "查询" in self.task
        return AgentState.TOOL_CALLING if need_tool else AgentState.ANSWERING

    def _call_tool(self) -> AgentState:
        """工具调用阶段：模拟执行并回到回答阶段。"""
        self.history.append("工具执行完成")
        return AgentState.ANSWERING

    def _answer(self) -> AgentState:
        """回答阶段：生成最终答复。"""
        self.history.append(call_llm(f"基于记录生成答案: {self.task}"))
        return AgentState.DONE

    def run(self) -> AgentState:
        """驱动状态机循环，返回终止状态。"""
        for _ in range(self.max_steps):
            handler: Optional[Transition] = self.handlers.get(self.state)
            if handler is None:
                return self.state
            try:
                self.state = handler()
            except Exception as exc:  # 兜底：任何异常都进入失败态
                self.history.append(f"异常: {exc}")
                self.state = AgentState.FAILED
            if self.state in (AgentState.DONE, AgentState.FAILED):
                return self.state
        self.state = AgentState.FAILED
        self.history.append("超出最大步数")
        return self.state


if __name__ == "__main__":
    wf = AgentWorkflow("查询天气并计算温差")
    final = wf.run()
    print("终止状态:", final.value)
    for idx, line in enumerate(wf.history, 1):
        print(f"{idx}. {line}")
