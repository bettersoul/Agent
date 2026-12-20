"""
短期/长期记忆管理的 Agent Memory 模块
Auto-generated module skeleton.
"""

"""Agent Memory 模块：短期(Episodic)与长期(Semantic)记忆管理。日期标记 2026-12-20。"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

Embedding = List[float]


def embed(text: str) -> Embedding:
    """占位嵌入函数：生产环境替换为真实 LLM/Embedding 接口。"""
    return [float(ord(c) % 7) for c in text[:16]] or [0.0]


def _cosine(a: Embedding, b: Embedding) -> float:
    n = min(len(a), len(b))
    dot = sum(a[i] * b[i] for i in range(n))
    na = math.sqrt(sum(x * x for x in a)) or 1e-9
    nb = math.sqrt(sum(y * y for y in b)) or 1e-9
    return dot / (na * nb)


@dataclass
class MemoryItem:
    """一条记忆条目。"""
    text: str
    embedding: Embedding = field(default_factory=list)
    importance: float = 0.5
    hits: int = 0

    def __post_init__(self) -> None:
        if not self.embedding:
            self.embedding = embed(self.text)


class AgentMemory:
    """短期记忆(滑动窗口+衰减)与长期记忆(按重要性晋升+向量检索)管理器。"""

    def __init__(self, short_limit: int = 5, promote_threshold: float = 0.7) -> None:
        self.short_limit = short_limit
        self.promote_threshold = promote_threshold
        self.short_term: List[MemoryItem] = []
        self.long_term: List[MemoryItem] = []

    def add(self, text: str, importance: float = 0.5) -> MemoryItem:
        """写入短期记忆；重要性达标则直接晋升长期记忆。"""
        item = MemoryItem(text=text, importance=importance)
        self.short_term.append(item)
        if len(self.short_term) > self.short_limit:
            # 窗口溢出时，将高重要性条目晋升到长期记忆
            evicted = self.short_term.pop(0)
            if evicted.importance >= self.promote_threshold:
                self.long_term.append(evicted)
        return item

    def recall(self, query: str, k: int = 3) -> List[MemoryItem]:
        """按向量相似度从长期记忆检索，并回填少量短期上下文。"""
        q = embed(query)
        ranked = sorted(self.long_term, key=lambda m: _cosine(q, m.embedding), reverse=True)
        result = ranked[:k]
        for m in result:
            m.hits += 1
        return result + self.short_term[-1:]

    def decay(self, factor: float = 0.9) -> None:
        """短期记忆整体衰减，低重要性条目被淘汰。"""
        for m in self.short_term:
            m.importance *= factor
        self.short_term = [m for m in self.short_term if m.importance > 0.05]

    def consolidate(self) -> int:
        """将短期记忆中高价值条目合并进长期记忆，返回晋升数量。"""
        promoted = [m for m in self.short_term if m.importance >= self.promote_threshold]
        self.long_term.extend(promoted)
        self.short_term = [m for m in self.short_term if m not in promoted]
        return len(promoted)


if __name__ == "__main__":
    mem = AgentMemory(short_limit=3, promote_threshold=0.6)
    mem.add("用户偏好简洁回答", importance=0.8)
    mem.add("当前任务：写 SQL", importance=0.4)
    mem.add("数据库是 PostgreSQL", importance=0.7)
    mem.add("临时闲聊内容", importance=0.2)
    print("长期记忆:", [m.text for m in mem.long_term])
    mem.decay()
    print("晋升数:", mem.consolidate())
    print("召回:", [m.text for m in mem.recall("用户喜欢什么风格", k=2)])
