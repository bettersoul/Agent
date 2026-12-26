"""
语义缓存相似度去重与旧项清理
Auto-generated module skeleton.
"""

"""语义缓存：相似度去重与旧项清理。核心策略：插入时若与已有项余弦相似度超阈值则复用旧项，
并延迟删除过期条目，避免缓存无限膨胀。
日期: 2026-12-26
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple, Any

Vector = List[float]


def cosine(a: Vector, b: Vector) -> float:
    """计算两个向量的余弦相似度，零向量返回 0.0。"""
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return sum(x * y for x, y in zip(a, b)) / (na * nb)


def embed(text: str) -> Vector:
    """LLM 嵌入占位函数：真实环境替换为向量服务调用。"""
    vec = [0.0] * 8
    for i, ch in enumerate(text):
        vec[i % 8] += (ord(ch) % 13) / 13.0
    return vec


@dataclass
class CacheEntry:
    """单条语义缓存项。"""
    key: str
    vector: Vector
    value: Any
    created: float = field(default_factory=time.time)
    hits: int = 0


class SemanticCache:
    """基于向量相似度的去重缓存，支持 TTL 过期与容量淘汰。"""

    def __init__(self, threshold: float = 0.9, ttl: float = 3600.0,
                 max_size: int = 1024, embedder: Callable[[str], Vector] = embed) -> None:
        self.threshold = threshold
        self.ttl = ttl
        self.max_size = max_size
        self.embedder = embedder
        self._items: Dict[str, CacheEntry] = {}

    def _is_expired(self, entry: CacheEntry, now: float) -> bool:
        """判断条目是否超出存活时间。"""
        return now - entry.created > self.ttl

    def purge_expired(self) -> int:
        """清理所有已过期条目，返回被删除数量。"""
        now = time.time()
        stale = [k for k, e in self._items.items() if self._is_expired(e, now)]
        for k in stale:
            del self._items[k]
        return len(stale)

    def _find_similar(self, vec: Vector) -> Optional[CacheEntry]:
        """在未过期条目中查找相似度最高的项，超过阈值才返回。"""
        best: Optional[CacheEntry] = None
        best_score = self.threshold
        for entry in self._items.values():
            score = cosine(vec, entry.vector)
            if score >= best_score:
                best, best_score = entry, score
        return best

    def put(self, text: str, value: Any) -> str:
        """写入缓存；若命中相似旧项则复用其 key 并更新值，否则新建条目。"""
        vec = self.embedder(text)
        self.purge_expired()
        similar = self._find_similar(vec)
        if similar is not None:
            similar.value = value
            similar.created = time.time()
            return similar.key
        if len(self._items) >= self.max_size:
            victim = min(self._items.values(), key=lambda e: (e.hits, e.created))
            del self._items[victim.key]
        key = f"k{len(self._items)}_{int(time.time() * 1000)}"
        self._items[key] = CacheEntry(key=key, vector=vec, value=value)
        return key

    def get(self, text: str) -> Tuple[Optional[str], Any]:
        """查询缓存，返回 (key, value)；未命中返回 (None, None)。"""
        vec = self.embedder(text)
        self.purge_expired()
        entry = self._find_similar(vec)
        if entry is None:
            return None, None
        entry.hits += 1
        return entry.key, entry.value

    def stats(self) -> Dict[str, int]:
        """返回当前条目数与已过期条目数。"""
        now = time.time()
        return {
            "total": len(self._items),
            "expired": sum(1 for e in self._items.values() if self._is_expired(e, now)),
        }


if __name__ == "__main__":
    cache = SemanticCache(threshold=0.85, ttl=1.0, max_size=3)
    k1 = cache.put("hello world", "greeting")
    k2 = cache.put("hello world!", "greeting2")   # 语义相近，应复用
    print("reused:", k1 == k2, cache.get("hello world"))
    cache.put("python cache", "topic")
    cache.put("agent design", "topic2")
    print("stats:", cache.stats())
    time.sleep(1.1)
    print("purged:", cache.purge_expired(), "after:", cache.stats())
