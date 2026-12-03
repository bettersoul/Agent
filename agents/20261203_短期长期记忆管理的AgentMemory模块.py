"""
短期/长期记忆管理的 Agent Memory 模块
Auto-generated module skeleton.
"""

"""Agent Memory 模块：短期/长期记忆管理（2026-12-03）。"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional


def embed(text: str) -> List[float]:
    """占位向量化函数，实际由 LLM/Embedding 接口实现。"""
    return [float((ord(c) % 97)) for c in text[:8]] or [0.0]


def _sim(a: List[float], b: List[float]) -> float:
    n = min(len(a), len(b))
    if n == 0:
        return 0.0
    dot = sum(a[i] * b[i] for i in range(n))
    na = sum(x * x for x in a[:n]) ** 0.5
    nb = sum(x * x for x in b[:n]) ** 0.5
    return dot / (na * nb) if na and nb else 0.0


@dataclass
class MemoryItem:
    """单条记忆。"""
    content: str
    vector: List[float]
    created: float = field(default_factory=time.time)
    hits: int = 0


class AgentMemory:
    """双层记忆：短期窗口 + 长期存储，支持检索与沉淀。

    - 短期：按容量淘汰最旧条目，保留近期上下文。
    - 长期：短期溢出时写入，按向量相似度检索，可被召回。
    """

    def __init__(self, short_capacity: int = 5, long_capacity: int = 100) -> None:
        self.short: List[MemoryItem] = []
        self.long: List[MemoryItem] = []
        self.short_capacity = short_capacity
        self.long_capacity = long_capacity

    def add(self, content: str) -> None:
        """写入一条记忆，溢出时向长期记忆沉淀。"""
        item = MemoryItem(content=content, vector=embed(content))
        self.short.append(item)
        if len(self.short) > self.short_capacity:
            self._consolidate(self.short.pop(0))

    def _consolidate(self, item: MemoryItem) -> None:
        """将短期条目写入长期记忆，超容量淘汰最旧。"""
        self.long.append(item)
        if len(self.long) > self.long_capacity:
            self.long.pop(0)

    def recall(self, query: str, top_k: int = 3, threshold: float = 0.3) -> List[str]:
        """按相似度从短期与长期记忆中检索内容。"""
        qv = embed(query)
        pool = self.short + self.long
        scored = [(item, _sim(qv, item.vector)) for item in pool]
        scored = [s for s in scored if s[1] >= threshold]
        scored.sort(key=lambda x: x[1], reverse=True)
        result = []
        for item, _ in scored[:top_k]:
            item.hits += 1
            result.append(item.content)
        return result

    def stats(self) -> Dict[str, int]:
        """返回记忆规模统计。"""
        return {"short": len(self.short), "long": len(self.long)}


if __name__ == '__main__':
    mem = AgentMemory(short_capacity=2)
    for text in ["用户喜欢咖啡", "用户住在上海", "用户是工程师", "用户偏好简洁回答"]:
        mem.add(text)
    print("stats:", mem.stats())
    print("recall:", mem.recall("用户偏好"))
