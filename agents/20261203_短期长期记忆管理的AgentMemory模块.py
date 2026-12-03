"""
短期/长期记忆管理的 Agent Memory 模块
Auto-generated module skeleton.
"""

"""短期/长期记忆管理模块。日期: 2026-12-03"""
from __future__ import annotations
import time
import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class MemoryItem:
    """单条记忆条目。"""
    content: str
    created_at: float = field(default_factory=time.time)
    last_access: float = field(default_factory=time.time)
    importance: float = 1.0
    hits: int = 0


class AgentMemory:
    """双层记忆管理器：短期缓冲 + 长期存储。

    短期记忆为容量受限的 FIFO 缓冲（模拟工作记忆），溢出时按重要度
    晋升到长期记忆；长期记忆使用重要度与访问频次加权的衰减分数进行
    检索与淘汰。
    """

    def __init__(self, short_capacity: int = 5, long_capacity: int = 50,
                 decay: float = 0.01) -> None:
        self.short_capacity = short_capacity
        self.long_capacity = long_capacity
        self.decay = decay
        self.short_term: List[MemoryItem] = []
        self.long_term: Dict[int, MemoryItem] = {}
        self._next_id = 0

    # ---------- 写入 ----------
    def remember(self, content: str, importance: float = 1.0) -> None:
        """写入一条新记忆到短期缓冲区，必要时晋升。"""
        item = MemoryItem(content, importance=importance)
        self.short_term.append(item)
        while len(self.short_term) > self.short_capacity:
            self._promote(self.short_term.pop(0))

    def _promote(self, item: MemoryItem) -> None:
        """将记忆晋升到长期存储。"""
        self.long_term[self._next_id] = item
        self._next_id += 1
        if len(self.long_term) > self.long_capacity:
            self._evict()

    def _evict(self) -> None:
        """淘汰长期记忆中分数最低的条目。"""
        worst = min(self.long_term, key=self._score)
        del self.long_term[worst]

    def _score(self, mid: int) -> float:
        """计算长期记忆的检索分数：重要度 + 命中奖励 - 时间衰减。"""
        it = self.long_term[mid]
        age = time.time() - it.last_access
        return it.importance + 0.2 * it.hits - self.decay * age

    # ---------- 读取 ----------
    def recall(self, keyword: str, top_k: int = 3) -> List[str]:
        """按关键字检索短期与长期记忆，返回最相关的内容。"""
        found: List[tuple[float, MemoryItem]] = []
        for it in self.short_term:
            if keyword in it.content:
                found.append((it.importance + 1.0, it))
        for mid, it in self.long_term.items():
            if keyword in it.content:
                found.append((self._score(mid), it))
        found.sort(key=lambda x: x[0], reverse=True)
        results: List[str] = []
        for _, it in found[:top_k]:
            it.hits += 1
            it.last_access = time.time()
            results.append(it.content)
        return results

    def stats(self) -> Dict[str, int]:
        """返回当前两层记忆的容量占用情况。"""
        return {"short": len(self.short_term), "long": len(self.long_term)}


if __name__ == "__main__":
    mem = AgentMemory(short_capacity=3, long_capacity=5)
    for i in range(6):
        mem.remember(f"任务{i}已完成", importance=1.0 + i * 0.3)
    print("记忆分布:", mem.stats())
    print("检索 '任务':", mem.recall("任务", top_k=3))
    print("再次检索:", mem.recall("任务", top_k=2))
