"""
Agent 的上下文压缩与摘要策略
Auto-generated module skeleton.
"""

"""Agent 上下文压缩与摘要策略模块 (2026-12-17)。"""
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
    pinned: bool = False

    def __post_init__(self) -> None:
        if self.tokens <= 0:
            self.tokens = max(1, len(self.content) // 4)


Summarizer = Callable[[List[Message]], str]


def default_summarizer(messages: List[Message]) -> str:
    """占位摘要函数：真实场景应替换为 LLM 调用。"""
    digest = hashlib.sha1("|".join(m.content for m in messages).encode()).hexdigest()[:8]
    return f"[summary:{len(messages)} msgs, digest={digest}]"


class ContextCompressor:
    """在 token 预算内压缩 Agent 上下文。

    策略：保留 pinned 消息与最近窗口，将更早的消息合并为摘要消息。
    """

    def __init__(self, budget: int, keep_recent: int = 4,
                 summarizer: Summarizer = default_summarizer) -> None:
        self.budget = budget
        self.keep_recent = keep_recent
        self.summarizer = summarizer

    @staticmethod
    def _total(msgs: Iterable[Message]) -> int:
        return sum(m.tokens for m in msgs)

    def compress(self, history: List[Message]) -> List[Message]:
        """返回不超过预算的消息列表。"""
        if self._total(history) <= self.budget:
            return list(history)
        pinned = [m for m in history if m.pinned]
        rest = [m for m in history if not m.pinned]
        recent = rest[-self.keep_recent:] if self.keep_recent > 0 else []
        older = rest[: len(rest) - len(recent)]
        result: List[Message] = []
        if older:
            summary = Message(role="system", content=self.summarizer(older), pinned=True)
            result.append(summary)
        result.extend(pinned)
        result.extend(recent)
        # 若仍超预算，从最旧的非 pinned 消息开始丢弃
        while self._total(result) > self.budget and len(result) > 1:
            idx = next((i for i, m in enumerate(result) if not m.pinned), None)
            if idx is None:
                break
            result.pop(idx)
        return result


if __name__ == '__main__':
    msgs = [Message("user" if i % 2 == 0 else "assistant", f"message number {i} " * 8,
                    pinned=(i == 0)) for i in range(20)]
    out = ContextCompressor(budget=120, keep_recent=3).compress(msgs)
    print(f"before={len(msgs)} after={len(out)} tokens={sum(m.tokens for m in out)}")
    print(out[0].content, "|", out[-1].content[:30])
