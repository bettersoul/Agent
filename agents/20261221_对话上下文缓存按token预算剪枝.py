"""
对话上下文缓存按 token 预算剪枝
Auto-generated module skeleton.
"""

# -*- coding: utf-8 -*-
"""对话上下文缓存按 token 预算剪枝。日期标记: 2026-12-21"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional


@dataclass
class Message:
    """一条对话消息。"""
    role: str
    content: str
    tokens: int


def estimate_tokens(text: str) -> int:
    """粗略估算 token 数（占位实现，实际可接入 tokenizer）。"""
    return max(1, (len(text) + 3) // 4)


def make_message(role: str, content: str) -> Message:
    """构造消息并估算 token。"""
    return Message(role=role, content=content, tokens=estimate_tokens(content))


class ContextCache:
    """按 token 预算维护对话上下文的缓存。

    超出预算时优先丢弃较早的历史消息，保留系统提示与最近消息。
    支持在剪枝前后对消息内容做压缩（例如调用 LLM 摘要）。
    """

    def __init__(
        self,
        budget: int,
        summarizer: Optional[Callable[[List[Message]], str]] = None,
    ) -> None:
        self.budget: int = budget
        self.summarizer = summarizer
        self.messages: List[Message] = []

    def add(self, msg: Message) -> None:
        """追加消息并触发剪枝。"""
        self.messages.append(msg)
        self._prune()

    def total_tokens(self) -> int:
        """当前上下文占用的 token 总数。"""
        return sum(m.tokens for m in self.messages)

    def _prune(self) -> None:
        """按预算剪枝：保留首条系统消息，其余按从旧到新丢弃。"""
        if self.total_tokens() <= self.budget:
            return
        system = [m for m in self.messages if m.role == "system"]
        rest = [m for m in self.messages if m.role != "system"]

        # 先尝试压缩被丢弃的历史，生成一条摘要消息
        dropped: List[Message] = []
        while rest and self.total_tokens() > self.budget:
            dropped.append(rest.pop(0))

        if dropped and self.summarizer is not None:
            summary_text = self.summarizer(dropped)
            rest.insert(0, make_message("system", summary_text))

        # 若仍超预算，继续从旧到新丢弃（含摘要）
        while rest and (sum(m.tokens for m in system + rest) > self.budget):
            rest.pop(0)

        self.messages = system + rest

    def context_text(self) -> str:
        """渲染为可发送给模型的上下文文本。"""
        return "\n".join(f"{m.role}: {m.content}" for m in self.messages)


if __name__ == "__main__":
    def _summarize(msgs: List[Message]) -> str:
        joined = " | ".join(m.content for m in msgs)
        return "摘要: " + joined[:60]

    cache = ContextCache(budget=60, summarizer=_summarize)
    cache.add(make_message("system", "你是一个简洁的助手。"))
    for i in range(12):
        cache.add(make_message("user" if i % 2 == 0 else "assistant", f"第{i}轮对话内容，讨论 token 预算与缓存剪枝策略。"))

    print("总 token:", cache.total_tokens(), "预算:", cache.budget)
    print("保留消息数:", len(cache.messages))
    print(cache.context_text())
