"""
对话上下文缓存按 token 预算剪枝
Auto-generated module skeleton.
"""

"""对话上下文缓存按 token 预算剪枝模块 (2026-12-21)。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Iterable, Optional


@dataclass
class Message:
    """单条对话消息。"""
    role: str
    content: str
    tokens: int = 0
    pinned: bool = False

    def count(self, counter: Callable[[str], int]) -> "Message":
        self.tokens = counter(self.content)
        return self


@dataclass
class ContextCache:
    """按 token 预算维护对话上下文的缓存。

    保留规则: 系统消息与 pinned 消息必留; 其余按从新到旧填充,
    超出预算时丢弃最旧的非固定消息。被丢弃的消息进入 evicted 列表,
    可按需恢复(用于回溯或审计)。
    """
    budget: int
    counter: Callable[[str], int]
    messages: list[Message] = field(default_factory=list)
    evicted: list[Message] = field(default_factory=list)

    def used_tokens(self) -> int:
        """当前保留消息占用的 token 总数。"""
        return sum(m.tokens for m in self.messages)

    def add(self, role: str, content: str, pinned: bool = False) -> Message:
        """追加一条消息并立即执行剪枝。"""
        msg = Message(role, content, pinned=pinned).count(self.counter)
        self.messages.append(msg)
        self.prune()
        return msg

    def prune(self) -> list[Message]:
        """按预算剪枝, 返回本次被驱逐的消息。"""
        total = self.used_tokens()
        if total <= self.budget:
            return []
        removed: list[Message] = []
        # 从最旧开始, 跳过固定消息; 系统消息同样受保护
        for msg in list(self.messages):
            if total <= self.budget:
                break
            if msg.pinned or msg.role == "system":
                continue
            self.messages.remove(msg)
            removed.append(msg)
            total -= msg.tokens
        self.evicted.extend(removed)
        return removed

    def restore(self, index: int) -> Optional[Message]:
        """从驱逐区恢复一条消息, 若预算不足则返回 None。"""
        if not (0 <= index < len(self.evicted)):
            return None
        msg = self.evicted[index]
        if self.used_tokens() + msg.tokens > self.budget:
            return None
        self.evicted.pop(index)
        self.messages.append(msg)
        self.messages.sort(key=lambda m: 0 if m.role == "system" else 1)
        return msg

    def render(self) -> list[tuple[str, str]]:
        """导出为 (role, content) 列表, 供 LLM 调用。"""
        return [(m.role, m.content) for m in self.messages]


def approximate_counter(text: str) -> int:
    """占位 token 计数器: 每 4 个字符约 1 token。"""
    return max(1, len(text) // 4)


def call_llm(messages: list[tuple[str, str]]) -> str:
    """占位 LLM 调用接口。"""
    return f"[stub] received {len(messages)} messages"


if __name__ == "__main__":
    cache = ContextCache(budget=60, counter=approximate_counter)
    cache.add("system", "你是一个严谨的助手。", pinned=True)
    for i in range(1, 6):
        cache.add("user", f"第 {i} 轮问题: " + "内容" * 6)
        cache.add("assistant", f"第 {i} 轮回答: " + "答复" * 6)
    print("used:", cache.used_tokens(), "budget:", cache.budget)
    print("evicted:", len(cache.evicted))
    print(call_llm(cache.render()))
