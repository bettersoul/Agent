"""
带记忆的对话式 Agent 会话管理
Auto-generated module skeleton.
"""

"""带记忆的对话式 Agent 会话管理模块 (2026-12-11)。"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional


@dataclass
class Message:
    """单条对话消息。"""
    role: str  # user / assistant / system
    content: str
    ts: float = field(default_factory=time.time)


def call_llm(messages: List[Dict[str, str]]) -> str:
    """占位 LLM 调用，真实实现替换此处即可。"""
    return f"[echo] {messages[-1]['content']}"


class SessionAgent:
    """带短期记忆与摘要压缩的对话式 Agent 会话管理器。

    维护一个会话窗口内的消息历史，超过阈值时把最旧的消息压缩成摘要，
    保证上下文长度可控，同时保留关键记忆。
    """

    def __init__(self, session_id: str, max_messages: int = 8) -> None:
        self.session_id: str = session_id
        self.max_messages: int = max(2, max_messages)
        self.history: List[Message] = [Message("system", "你是一个乐于助人的助手。")]
        self.summary: str = ""

    def _compress(self) -> None:
        """将超窗的旧消息折叠进摘要。"""
        excess = len(self.history) - self.max_messages
        if excess <= 0:
            return
        dropped = self.history[1:1 + excess]  # 保留 system 消息
        text = " ".join(m.content for m in dropped)
        self.summary = (self.summary + " " + text).strip()[:500]
        self.history = [self.history[0]] + self.history[1 + excess:]

    def _build_payload(self) -> List[Dict[str, str]]:
        """构造发送给 LLM 的上下文。"""
        payload = [{"role": "system", "content": self.history[0].content}]
        if self.summary:
            payload.append({"role": "system", "content": f"历史摘要: {self.summary}"})
        payload.extend({"role": m.role, "content": m.content} for m in self.history[1:])
        return payload

    def ask(self, user_input: str) -> str:
        """接收用户输入，返回 Agent 回复。"""
        self.history.append(Message("user", user_input))
        self._compress()
        reply = call_llm(self._build_payload())
        self.history.append(Message("assistant", reply))
        self._compress()
        return reply

    def reset(self) -> None:
        """清空记忆。"""
        self.history = [self.history[0]]
        self.summary = ""

    def export(self) -> str:
        """导出会话为 JSON。"""
        return json.dumps(
            {"session_id": self.session_id, "summary": self.summary,
             "history": [asdict(m) for m in self.history]},
            ensure_ascii=False,
        )


if __name__ == "__main__":
    agent = SessionAgent("demo-session", max_messages=4)
    for q in ["你好", "我叫小林", "今天天气如何", "帮我记住我喜欢咖啡", "我叫什么？"]:
        print(f"用户: {q}\nAgent: {agent.ask(q)}\n")
    print("摘要:", agent.summary)
    print("导出:", agent.export()[:120], "...")
