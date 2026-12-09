"""
带记忆的对话式 Agent 会话管理
Auto-generated module skeleton.
"""

"""带记忆的对话式 Agent 会话管理模块（2026-12-10）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


@dataclass
class Message:
    """单条对话消息。"""

    role: str  # "user" | "assistant" | "system"
    content: str


def _default_llm(history: List[Message]) -> str:
    """占位 LLM 调用：真实实现应替换为模型接口。"""
    last = history[-1].content if history else ""
    return f"[reply] 收到: {last}"


class ConversationAgent:
    """带短期记忆的对话式 Agent 会话管理器。

    维护多轮消息历史，支持记忆窗口裁剪、会话重置与可插拔 LLM。
    """

    def __init__(
        self,
        llm: Callable[[List[Message]], str] = _default_llm,
        max_turns: int = 10,
        system_prompt: Optional[str] = None,
    ) -> None:
        self._llm = llm
        self._max_turns = max(1, max_turns)
        self._history: List[Message] = []
        if system_prompt:
            self._history.append(Message("system", system_prompt))

    @property
    def history(self) -> List[Message]:
        """返回当前消息历史（只读副本）。"""
        return list(self._history)

    def _trim(self) -> None:
        """按最大轮数裁剪历史，保留 system 消息。"""
        sys_msgs = [m for m in self._history if m.role == "system"]
        convo = [m for m in self._history if m.role != "system"]
        limit = self._max_turns * 2
        if len(convo) > limit:
            convo = convo[-limit:]
        self._history = sys_msgs + convo

    def chat(self, user_input: str) -> str:
        """接收用户输入，追加记忆并返回 Agent 回复。"""
        self._history.append(Message("user", user_input))
        self._trim()
        reply = self._llm(self._history)
        self._history.append(Message("assistant", reply))
        self._trim()
        return reply

    def reset(self, keep_system: bool = True) -> None:
        """重置会话，可选择保留 system 提示。"""
        self._history = (
            [m for m in self._history if m.role == "system"]
            if keep_system
            else []
        )

    def summary(self) -> Dict[str, int]:
        """返回各角色消息数量统计。"""
        counts: Dict[str, int] = {}
        for m in self._history:
            counts[m.role] = counts.get(m.role, 0) + 1
        return counts


if __name__ == "__main__":
    agent = ConversationAgent(system_prompt="你是一个简洁的助手。", max_turns=3)
    for text in ["你好", "帮我记一下：明天开会", "刚才我说了什么？"]:
        print("用户:", text)
        print("助手:", agent.chat(text))
    print("统计:", agent.summary())
    agent.reset()
    print("重置后:", agent.history)
