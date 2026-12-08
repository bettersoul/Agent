"""
带记忆的对话式 Agent 会话管理
Auto-generated module skeleton.
"""

# -*- coding: utf-8 -*-
"""带记忆的对话式 Agent 会话管理 (2026-12-08)。"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


def call_llm(messages: List[Dict[str, str]]) -> str:
    """占位 LLM 接口：返回基于最后一条用户消息的模拟回复。"""
    last = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
    return f"[LLM] 已理解: {last}"


@dataclass
class Session:
    """单个会话状态：保存历史消息、记忆摘要与元数据。"""
    session_id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    history: List[Dict[str, str]] = field(default_factory=list)
    memory: Dict[str, str] = field(default_factory=dict)
    max_turns: int = 20

    def add(self, role: str, content: str) -> None:
        self.history.append({"role": role, "content": content})
        if len(self.history) > self.max_turns * 2:
            self._compress()

    def _compress(self) -> None:
        """裁剪早期消息，并把摘要写入记忆。"""
        dropped = self.history[: len(self.history) // 2]
        self.memory["summary"] = " | ".join(m["content"] for m in dropped)[:200]
        self.history = self.history[len(dropped):]


class ConversationAgent:
    """带记忆的对话式 Agent，管理多会话与上下文注入。"""

    def __init__(self, llm: Callable[[List[Dict[str, str]]], str] = call_llm) -> None:
        self._sessions: Dict[str, Session] = {}
        self._llm = llm

    def new_session(self) -> Session:
        """创建新会话并登记。"""
        s = Session()
        self._sessions[s.session_id] = s
        return s

    def _build_context(self, session: Session) -> List[Dict[str, str]]:
        """拼接系统提示、记忆摘要与最近历史。"""
        ctx: List[Dict[str, str]] = [{"role": "system", "content": "你是一个有记忆的助手。"}]
        if session.memory.get("summary"):
            ctx.append({"role": "system", "content": f"历史记忆: {session.memory['summary']}"})
        ctx.extend(session.history)
        return ctx

    def chat(self, session_id: str, user_input: str) -> str:
        """处理一轮用户输入，返回 Agent 回复。"""
        session = self._sessions.get(session_id)
        if session is None:
            raise KeyError(f"未找到会话: {session_id}")
        session.add("user", user_input)
        reply = self._llm(self._build_context(session))
        session.add("assistant", reply)
        return reply

    def recall(self, session_id: str) -> Dict[str, str]:
        """返回会话的长期记忆。"""
        return dict(self._sessions[session_id].memory)


if __name__ == '__main__':
    agent = ConversationAgent()
    sess = agent.new_session()
    print("会话 ID:", sess.session_id)
    for q in ["你好，我叫小明", "我喜欢 Python", "你还记得我吗？"]:
        print(f"用户: {q}")
        print(f"Agent: {agent.chat(sess.session_id, q)}")
    print("记忆:", agent.recall(sess.session_id))
    print("历史轮数:", len(sess.history))
