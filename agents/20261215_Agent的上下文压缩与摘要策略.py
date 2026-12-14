"""
Agent 的上下文压缩与摘要策略
Auto-generated module skeleton.
"""

"""Agent 上下文压缩与摘要策略模块 — 2026-12-15."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Callable, Iterable, List, Optional


@dataclass
class Message:
    """一条对话消息。"""
    role: str
    content: str
    tokens: int = 0

    def __post_init__(self) -> None:
        if self.tokens <= 0:
            self.tokens = max(1, len(self.content) // 4)


def _default_summarizer(messages: List[Message], budget: int) -> str:
    """占位摘要函数：真实场景应调用 LLM 生成压缩摘要。"""
    joined = " | ".join(f"{m.role}: {m.content}" for m in messages)
    return joined[: max(1, budget * 4)]


@dataclass
class ContextCompressor:
    """按 token 预算压缩 Agent 上下文，保留近期消息并对旧消息做摘要。"""
    max_tokens: int = 4000
    keep_recent: int = 4
    summarizer: Callable[[List[Message], int], str] = _default_summarizer
    cache: dict[str, str] = field(default_factory=dict)

    def _key(self, msgs: Iterable[Message]) -> str:
        h = hashlib.sha256()
        for m in msgs:
            h.update(f"{m.role}:{m.content}".encode())
        return h.hexdigest()

    def total_tokens(self, msgs: Iterable[Message]) -> int:
        return sum(m.tokens for m in msgs)

    def compress(self, history: List[Message]) -> List[Message]:
        """返回压缩后的消息列表，首个元素可能为摘要消息。"""
        if self.total_tokens(history) <= self.max_tokens:
            return list(history)
        recent = history[-self.keep_recent:]
        old = history[: -self.keep_recent]
        remaining = self.max_tokens - self.total_tokens(recent)
        key = self._key(old)
        summary = self.cache.get(key)
        if summary is None:
            budget = max(16, remaining // 4)
            summary = self.summarizer(old, budget)
            self.cache[key] = summary
        head = Message(role="summary", content=summary)
        return [head] + recent


if __name__ == "__main__":
    msgs = [Message("user", f"第 {i} 轮提问：" + "内容" * 10) for i in range(1, 13)]
    comp = ContextCompressor(max_tokens=200, keep_recent=3)
    print("原始 tokens:", comp.total_tokens(msgs))
    out = comp.compress(msgs)
    print("压缩后条数:", len(out), "tokens:", comp.total_tokens(out))
    print("摘要:", out[0].content[:60])
