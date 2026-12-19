"""
对话上下文缓存按 token 预算剪枝
Auto-generated module skeleton.
"""

"""对话上下文缓存按 token 预算剪枝 (2026-12-20)。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional


@dataclass
class Message:
    """一条对话消息。"""
    role: str
    content: str
    tokens: int
    pinned: bool = False


class ContextBudgetCache:
    """按 token 预算维护对话上下文，超预算时从最旧的非固定消息开始剪枝。

    保留最近的消息，优先丢弃更早的消息；pinned 消息永不被剪枝。
    """

    def __init__(self, max_tokens: int, counter: Optional[Callable[[str], int]] = None) -> None:
        if max_tokens <= 0:
            raise ValueError("max_tokens must be positive")
        self.max_tokens = max_tokens
        self._counter = counter or (lambda s: max(1, len(s) // 4))
        self._messages: List[Message] = []

    @property
    def used_tokens(self) -> int:
        return sum(m.tokens for m in self._messages)

    def add(self, role: str, content: str, pinned: bool = False) -> List[Message]:
        """追加消息并按预算剪枝，返回被丢弃的消息列表。"""
        msg = Message(role, content, self._counter(content), pinned)
        self._messages.append(msg)
        return self._prune()

    def _prune(self) -> List[Message]:
        dropped: List[Message] = []
        while self.used_tokens > self.max_tokens:
            victim = next((m for m in self._messages if not m.pinned), None)
            if victim is None:
                break
            self._messages.remove(victim)
            dropped.append(victim)
        return dropped

    def snapshot(self) -> List[dict]:
        """导出当前上下文，供 LLM 调用使用。"""
        return [{"role": m.role, "content": m.content} for m in self._messages]


if __name__ == "__main__":
    cache = ContextBudgetCache(max_tokens=50, counter=lambda s: len(s))
    cache.add("system", "你是助手", pinned=True)
    for i in range(6):
        dropped = cache.add("user", f"第{i}条较长的问题内容用于测试剪枝效果")
        print(f"after {i}: used={cache.used_tokens}, dropped={[d.content[:6] for d in dropped]}")
    print("snapshot:", cache.snapshot())
