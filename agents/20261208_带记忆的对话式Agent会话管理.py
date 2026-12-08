"""
带记忆的对话式 Agent 会话管理
Auto-generated module skeleton.
"""

# -*- coding: utf-8 -*-
"""带记忆的对话式 Agent 会话管理模块（2026-12-08）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


def llm_chat(messages: List[Dict[str, str]]) -> str:
    """占位 LLM 调用：真实实现应返回模型回复。"""
    return f"[echo] {messages[-1]['content'] if messages else ''}"


@dataclass
class Turn:
    """单轮对话记录。"""
    role: str
    content: str


@dataclass
class Session:
    """会话容器，保存多轮对话与元信息。"""
    session_id: str
    history: List[Turn] = field(default_factory=list)
    memory: Dict[str, str] = field(default_factory=dict)


class ConversationalAgent:
    """带记忆的对话式 Agent，管理多会话上下文与长期记忆。

    特性：
    - 按 session 隔离对话历史；
    - 维护跨轮次的键值记忆；
    - 发送消息时自动拼装最近 N 轮上下文与记忆。
    """

    def __init__(self, llm: Callable[[List[Dict[str, str]]], str] = llm_chat,
                 window: int = 6) -> None:
        self._llm = llm
        self._window = window
        self._sessions: Dict[str, Session] = {}

    def create_session(self, session_id: str) -> Session:
        """创建会话；若已存在则直接返回。"""
        if session_id not in self._sessions:
            self._sessions[session_id] = Session(session_id=session_id)
        return self._sessions[session_id]

    def remember(self, session_id: str, key: str, value: str) -> None:
        """写入长期记忆。"""
        self.create_session(session_id).memory[key] = value

    def _build_messages(self, session: Session, user_input: str) -> List[Dict[str, str]]:
        """构建发送给 LLM 的消息列表。"""
        messages: List[Dict[str, str]] = []
        if session.memory:
            mem = "; ".join(f"{k}={v}" for k, v in session.memory.items())
            messages.append({"role": "system", "content": f"记忆: {mem}"})
        for turn in session.history[-self._window:]:
            messages.append({"role": turn.role, "content": turn.content})
        messages.append({"role": "user", "content": user_input})
        return messages

    def send(self, session_id: str, user_input: str) -> str:
        """发送用户消息并返回 Agent 回复，同时更新历史。"""
        session = self.create_session(session_id)
        messages = self._build_messages(session, user_input)
        reply = self._llm(messages)
        session.history.append(Turn("user", user_input))
        session.history.append(Turn("assistant", reply))
        return reply

    def reset(self, session_id: str) -> None:
        """清空指定会话。"""
        self._sessions.pop(session_id, None)


if __name__ == '__main__':
    agent = ConversationalAgent()
    agent.remember("s1", "name", "小明")
    print(agent.send("s1", "你好，我叫什么？"))
    print(agent.send("s1", "今天天气如何？"))
    print("历史轮数:", len(agent._sessions["s1"].history))
    agent.reset("s1")
    print("重置后会话存在:", "s1" in agent._sessions)
