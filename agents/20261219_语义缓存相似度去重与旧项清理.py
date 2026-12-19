"""
语义缓存相似度去重与旧项清理
Auto-generated module skeleton.
"""

"""语义缓存相似度去重与旧项清理模块（2026-12-19）。"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple


@dataclass
class CacheEntry:
    """单条缓存项。"""
    key: str
    embedding: List[float]
    value: str
    created_at: float = field(default_factory=time.time)
    hits: int = 0


def cosine(a: List[float], b: List[float]) -> float:
    """计算余弦相似度，返回 [-1, 1]，空向量返回 0。"""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return 0.0 if na == 0 or nb == 0 else dot / (na * nb)


class SemanticCache:
    """基于向量相似度的缓存，支持近似去重与过期/容量清理。"""

    def __init__(self, threshold: float = 0.92, ttl: float = 3600.0,
                 max_items: int = 256,
                 embed_fn: Optional[Callable[[str], List[float]]] = None) -> None:
        self.threshold = threshold
        self.ttl = ttl
        self.max_items = max_items
        self.embed_fn = embed_fn or self._default_embed
        self._entries: Dict[str, CacheEntry] = {}

    @staticmethod
    def _default_embed(text: str) -> List[float]:
        """占位嵌入函数：按字符哈希得到 16 维向量。"""
        vec = [0.0] * 16
        for i, ch in enumerate(text):
            vec[hash(ch) % 16] += 1.0 + (i % 3)
        return vec

    def get(self, query: str) -> Optional[str]:
        """查询缓存；命中则更新命中计数并返回结果。"""
        self.purge()
        qv = self.embed_fn(query)
        best: Optional[CacheEntry] = None
        best_sim = 0.0
        for e in self._entries.values():
            sim = cosine(qv, e.embedding)
            if sim > best_sim:
                best_sim, best = sim, e
        if best is not None and best_sim >= self.threshold:
            best.hits += 1
            return best.value
        return None

    def set(self, query: str, value: str) -> str:
        """写入缓存；若存在高相似旧项则覆盖并返回去重动作。"""
        vec = self.embed_fn(query)
        dup_key: Optional[str] = None
        dup_sim = 0.0
        for k, e in self._entries.items():
            sim = cosine(vec, e.embedding)
            if sim >= self.threshold and sim > dup_sim:
                dup_sim, dup_key = sim, k
        if dup_key is not None:
            old = self._entries[dup_key]
            self._entries.pop(dup_key)
            entry = CacheEntry(query, vec, value, hits=old.hits + 1)
            self._entries[query] = entry
            action = "dedup"
        else:
            self._entries[query] = CacheEntry(query, vec, value)
            action = "insert"
        self._evict_for_capacity()
        return action

    def purge(self) -> int:
        """清理过期项，返回删除数量。"""
        now = time.time()
        expired = [k for k, e in self._entries.items()
                   if now - e.created_at > self.ttl]
        for k in expired:
            self._entries.pop(k, None)
        return len(expired)

    def _evict_for_capacity(self) -> None:
        """超出容量时按命中数最少、最旧优先淘汰。"""
        while len(self._entries) > self.max_items:
            victim = min(self._entries.values(),
                         key=lambda e: (e.hits, e.created_at))
            self._entries.pop(victim.key, None)

    def stats(self) -> Tuple[int, int]:
        """返回 (条目数, 总命中数)。"""
        return len(self._entries), sum(e.hits for e in self._entries.values())


if __name__ == '__main__':
    cache = SemanticCache(threshold=0.9, ttl=5.0, max_items=3)
    print(cache.set("你好世界", "hello"))
    print(cache.get("你好世界"))
    print(cache.set("你好世界！", "hello!"), cache.stats())
    for i in range(5):
        cache.set(f"query-{i}", f"v{i}")
    print("after capacity:", cache.stats())
    cache.ttl = 0.001
    time.sleep(0.01)
    print("purged:", cache.purge(), cache.stats())
