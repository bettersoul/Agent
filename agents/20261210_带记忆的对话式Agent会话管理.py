"""
带记忆的对话式 Agent 会话管理
Auto-generated module skeleton.
"""

"""带记忆的对话式 Agent 会话管理模块。

日期标记: 2026-12-10
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

Message = Dict[str, str]
LLM = Callable[[List[Message]], str]


def placeholder_llm(messages: List[Message]) -> str:
    """占位 LLM：返回最后一条用户消息的简单回显。"""
    return f"[echo] {messages[-1]['content']}" if messages else "[echo]"


@dataclass
class Session:
    """单个对话会话，维护消息历史与摘要记忆。

    Attributes:
        session_id: 会话唯一标识。
        max_turns: 保留的最大原始轮次（超出后压缩为摘要）。
        messages: 原始对话消息列表。
        summary: 已压缩的历史摘要文本。
    """

    session_id: str
    max_turns: int = 6
    messages: List[Message] = field(default_factory=list)
    summary: str = ""

    def add(self, role: str, content: str) -> None:
        """追加一条消息并在超限时压缩历史。"""
        self.messages.append({"role": role, "content": content})
        self._compress()

    def _compress(self) -> None:
        """将最早的消息压缩进摘要，保持上下文精简。"""
        if len(self.messages) <= self.max_turns:
            return
        overflow = self.messages[: len(self.messages) - self.max_turns]
        self.messages = self.messages[-self.max_turns:]
        joined = " ".join(f"{m['role']}:{m['content']}" for m in overflow)
        self.summary = (self.summary + " " + joined).strip()

    def context(self) -> List[Message]:
        """构造发送给 LLM 的上下文（摘要 + 最近消息）。"""
        ctx: List[Message] = []
        if self.summary:
            ctx.append({"role": "system", "content": f"历史摘要: {self.summary}"})
        return ctx + self.messages


class SessionManager:
    """会话管理器：负责创建、检索与驱动对话。"""

    def __init__(self, llm: Optional[LLM] = None, max_turns: int = 6) -> None:
        self.llm: LLM = llm or placeholder_llm
        self.max_turns = max_turns
        self._sessions: Dict[str, Session] = {}

    def get(self, session_id: str) -> Session:
        """获取或创建会话。"""
        if session_id not in self._sessions:
            self._sessions[session_id] = Session(session_id, self.max_turns)
        return self._sessions[session_id]

    def chat(self, session_id: str, user_input: str) -> Tuple[str, Session]:
        """处理一轮对话，返回 (回复, 会话对象)。"""
        session = self.get(session_id)
        session.add("user", user_input)
        reply = self.llm(session.context())
        session.add("assistant", reply)
        return reply, session


if __name__ == "__main__":
    manager = SessionManager(max_turns=4)
    for i, text in enumerate(["你好", "记住我喜欢咖啡", "我在学 Python", "晚安"], 1):
        reply, sess = manager.chat("demo", text)
        print(f"Turn {i} | user: {text} | agent: {reply}")
    print("摘要:", sess.summary or "(无)")
    print("当前消息数:", len(sess.messages))
