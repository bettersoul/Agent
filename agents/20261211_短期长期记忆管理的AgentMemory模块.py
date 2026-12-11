"""
短期/长期记忆管理的 Agent Memory 模块
Auto-generated module skeleton.
"""

"""Agent 记忆管理模块：短期记忆(工作记忆) + 长期记忆(重要事实沉淀)。"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import List, Callable, Optional


def _summarize(texts: List[str]) -> str:
    """占位 LLM 摘要函数：真实场景应调用 LLM 生成摘要。"""
    return " | ".join(t[:20] for t in texts[-3:])


@dataclass
class MemoryItem:
    """一条记忆条目。"""
    content: str
    weight: float = 1.0          # 重要度 0~1
    timestamp: float = field(default_factory=time.time)


class AgentMemory:
    """短期/长期记忆管理器。

    短期记忆容量有限，超出时按重要度淘汰并压缩为摘要；
    长期记忆通过重要度阈值筛选后持久保存，供检索使用。
    """

    def __init__(
        self,
        short_term_limit: int = 5,
        long_term_threshold: float = 0.7,
        summarizer: Optional[Callable[[List[str]], str]] = None,
    ) -> None:
        self.short_term_limit = short_term_limit
        self.long_term_threshold = long_term_threshold
        self.summarizer = summarizer or _summarize
        self.short_term: List[MemoryItem] = []
        self.long_term: List[MemoryItem] = []
        self._summary: str = ""

    def add(self, content: str, weight: float = 0.5) -> None:
        """写入一条记忆，重要度达标则同时沉淀到长期记忆。"""
        item = MemoryItem(content=content, weight=weight)
        self.short_term.append(item)
        if weight >= self.long_term_threshold:
            self.long_term.append(item)
        if len(self.short_term) > self.short_term_limit:
            self._evict()

    def _evict(self) -> None:
        """淘汰低重要度的短期记忆并压缩为摘要。"""
        self.short_term.sort(key=lambda x: x.weight)
        removed = self.short_term.pop(0)
        self._summary = self.summarizer(
            [self._summary, removed.content] if self._summary else [removed.content]
        )

    def recall(self, query: str, top_k: int = 3) -> List[str]:
        """基于关键词的简单检索，短期记忆优先，其次长期记忆。"""
        def match(items: List[MemoryItem]) -> List[str]:
            return [i.content for i in items if query in i.content]

        results = match(self.short_term) + match(self.long_term)
        return results[:top_k]

    def context(self) -> str:
        """构造可注入 LLM 的上下文文本。"""
        parts = list(self._summary.split(" | ")) if self._summary else []
        parts += [i.content for i in self.short_term]
        return "\n".join(p for p in parts if p)


if __name__ == "__main__":
    mem = AgentMemory(short_term_limit=3, long_term_threshold=0.8)
    mem.add("用户希望在周五前完成报告", weight=0.9)
    mem.add("用户喜欢喝美式咖啡", weight=0.3)
    mem.add("项目代号是 Falcon", weight=0.5)
    mem.add("用户是后端工程师", weight=0.4)
    mem.add("用户所在公司使用 Python", weight=0.2)
    print("=== 上下文 ===")
    print(mem.context())
    print("=== 检索 '用户' ===")
    print(mem.recall("用户"))
    print("=== 长期记忆数量 ===", len(mem.long_term))
