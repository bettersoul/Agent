"""
短期/长期记忆管理的 Agent Memory 模块
Auto-generated module skeleton.
"""

"""Agent Memory 模块：短期/长期记忆管理。

短期记忆基于固定容量的滑动窗口，长期记忆基于关键词索引 + 重要性打分。
日期标记: 2026-12-07
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


@dataclass
class MemoryItem:
    """单条记忆。"""
    content: str
    importance: float = 0.5
    created_at: float = field(default_factory=time.time)

    def score(self, query: str) -> float:
        """结合关键词命中与重要性/时效给出召回分。"""
        hit = 1.0 if query and query in self.content else 0.0
        recency = 1.0 / (1.0 + (time.time() - self.created_at) / 3600.0)
        return hit * 2.0 + self.importance + recency * 0.5


class AgentMemory:
    """管理一个 Agent 的短期与长期记忆。

    短期记忆保存最近的交互（容量有限，超出后最旧项被"巩固"进长期记忆）。
    长期记忆以简单倒排式关键词表存储，支持按查询召回 top-k。
    """

    def __init__(self, short_term_capacity: int = 8,
                 importance_fn: Optional[Callable[[str], float]] = None) -> None:
        self.capacity = short_term_capacity
        self.importance_fn = importance_fn or (lambda text: min(1.0, len(text) / 100.0))
        self._short: List[MemoryItem] = []
        self._long: List[MemoryItem] = []
        self._index: Dict[str, List[MemoryItem]] = {}

    # ---------- 写入 ----------
    def remember(self, content: str, importance: Optional[float] = None) -> None:
        """写入短期记忆；超容量时把最旧一条巩固进长期记忆。"""
        item = MemoryItem(content, importance if importance is not None
                          else self.importance_fn(content))
        self._short.append(item)
        while len(self._short) > self.capacity:
            self._consolidate(self._short.pop(0))

    def _consolidate(self, item: MemoryItem) -> None:
        """把一条记忆写入长期记忆并建立关键词索引。"""
        self._long.append(item)
        for kw in set(item.content.split()):
            self._index.setdefault(kw, []).append(item)

    # ---------- 读取 ----------
    def recall(self, query: str, top_k: int = 3) -> List[MemoryItem]:
        """在短期与长期记忆中召回与 query 最相关的 top_k 条。"""
        candidates = list(self._short)
        if query:
            candidates += self._index.get(query, [])
        else:
            candidates += self._long
        ranked = sorted(candidates, key=lambda m: m.score(query), reverse=True)
        return ranked[:top_k]

    def forget(self, threshold: float = 0.2) -> int:
        """清理长期记忆中重要性低于阈值的条目，返回清理数量。"""
        kept = [m for m in self._long if m.importance >= threshold]
        removed = len(self._long) - len(kept)
        self._long = kept
        self._index = {}
        for m in kept:
            for kw in set(m.content.split()):
                self._index.setdefault(kw, []).append(m)
        return removed

    def stats(self) -> Dict[str, int]:
        """返回记忆规模统计。"""
        return {"short": len(self._short), "long": len(self._long),
                "keywords": len(self._index)}


if __name__ == '__main__':
    mem = AgentMemory(short_term_capacity=3)
    for text in ["用户偏好中文回答", "部署环境是 kubernetes", "需要每日报告",
                 "报告格式用 markdown", "禁止外传密钥"]:
        mem.remember(text)
    print("stats:", mem.stats())
    for item in mem.recall("报告", top_k=2):
        print("recall:", item.content, f"score={item.score('报告'):.2f}")
    print("forgotten:", mem.forget(threshold=0.3), "| stats:", mem.stats())
