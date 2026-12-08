"""
Agent 的上下文压缩与摘要策略
Auto-generated module skeleton.
"""

"""Agent 上下文压缩与摘要策略模块。

日期: 2026-12-08
提供滑动窗口、摘要替换与混合压缩策略，控制 Agent 上下文长度。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional, Protocol

SummaryFn = Callable[[List["Message"]], str]


@dataclass
class Message:
    """单条对话消息。"""
    role: str
    content: str
    tokens: int = 0

    def __post_init__(self) -> None:
        if self.tokens <= 0:
            self.tokens = max(1, len(self.content) // 4)


@dataclass
class CompressResult:
    """压缩结果。"""
    messages: List[Message]
    total_tokens: int
    summarized: bool


def default_summarizer(msgs: List[Message]) -> str:
    """占位摘要器：真实场景可替换为 LLM 调用。"""
    snippets = " ".join(m.content[:24] for m in msgs)
    return f"[摘要] 早前 {len(msgs)} 条消息要点: {snippets}"


class Compressor(Protocol):
    """压缩策略协议。"""

    def compress(self, messages: List[Message], budget: int) -> CompressResult:
        ...


@dataclass
class WindowCompressor:
    """仅保留最近消息的滑动窗口策略。"""
    keep_recent: int = 4

    def compress(self, messages: List[Message], budget: int) -> CompressResult:
        kept = messages[-self.keep_recent:]
        out, total = [], 0
        for m in reversed(kept):
            if total + m.tokens > budget and out:
                break
            out.insert(0, m)
            total += m.tokens
        return CompressResult(out, total, False)


@dataclass
class HybridCompressor:
    """混合策略：旧消息摘要 + 保留最近原始消息。"""
    keep_recent: int = 4
    summarizer: SummaryFn = field(default=default_summarizer)

    def compress(self, messages: List[Message], budget: int) -> CompressResult:
        if not messages:
            return CompressResult([], 0, False)
        old, recent = messages[:-self.keep_recent], messages[-self.keep_recent:]
        out: List[Message] = []
        summarized = False
        if old:
            summary = Message("system", self.summarizer(old))
            out.append(summary)
            summarized = True
        out.extend(recent)
        total = sum(m.tokens for m in out)
        # 超预算时继续丢弃摘要之后最旧的消息
        while total > budget and len(out) > 1:
            dropped = out.pop(1)
            total -= dropped.tokens
            summarized = True
        return CompressResult(out, total, summarized)


if __name__ == "__main__":
    history = [Message("user", f"第{i}轮问题内容示例文本", 6) for i in range(10)]
    comp = HybridCompressor(keep_recent=3)
    res = comp.compress(history, budget=30)
    print(f"原始 {len(history)} 条 -> 压缩 {len(res.messages)} 条, tokens={res.total_tokens}")
    for m in res.messages:
        print(f"  [{m.role}] {m.content}")
