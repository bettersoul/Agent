"""
语义缓存相似度去重与旧项清理
Auto-generated module skeleton.
"""

"""语义缓存相似度去重与旧项清理模块（2026-12-15）。"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Sequence, Tuple

Embedding = Sequence[float]


def cosine(a: Embedding, b: Embedding) -> float:
    """计算两个向量的余弦相似度。"""
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return 0.0 if na == 0.0 or nb == 0.0 else dot / (na * nb)


@dataclass
class CacheItem:
    """缓存条目。"""
    key: str
    embedding: Embedding
    value: str
    created_at: float = field(default_factory=time.time)
    hits: int = 0


class SemanticCache:
    """基于向量相似度的语义缓存，支持去重写入与旧项清理。"""

    def __init__(
        self,
        ttl: float = 60.0,
        similarity_threshold: float = 0.92,
        max_items: int = 128,
        embed: Callable[[str], Embedding] | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.ttl = ttl
        self.threshold = similarity_threshold
        self.max_items = max_items
        self._embed = embed or (lambda text: [float(len(text)), 1.0])
        self._clock = clock
        self._items: Dict[str, CacheItem] = {}

    def _now(self) -> float:
        return self._clock()

    def lookup(self, text: str) -> str | None:
        """按语义相似度查找，命中则刷新命中次数。"""
        vec = self._embed(text)
        best: Tuple[float, CacheItem] | None = None
        for item in self._items.values():
            score = cosine(vec, item.embedding)
            if score >= self.threshold and (best is None or score > best[0]):
                best = (score, item)
        if best is None:
            return None
        best[1].hits += 1
        return best[1].value

    def put(self, text: str, value: str) -> bool:
        """写入缓存；若语义接近已存在项则去重合并，返回是否为新增。"""
        vec = self._embed(text)
        for item in self._items.values():
            if cosine(vec, item.embedding) >= self.threshold:
                item.value = value
                item.created_at = self._now()
                item.hits += 1
                return False
        key = f"{len(self._items)}-{self._now():.6f}"
        self._items[key] = CacheItem(key, vec, value, self._now())
        self._evict()
        return True

    def cleanup(self) -> List[str]:
        """清理过期条目并裁剪超限条目，返回被移除的 key 列表。"""
        now = self._now()
        dead = [k for k, it in self._items.items() if now - it.created_at > self.ttl]
        for k in dead:
            del self._items[k]
        return dead + self._evict()

    def _evict(self) -> List[str]:
        """按最近使用（命中少、陈旧优先）裁剪至容量上限。"""
        removed: List[str] = []
        while len(self._items) > self.max_items:
            victim = min(self._items.values(), key=lambda it: (it.hits, it.created_at))
            del self._items[victim.key]
            removed.append(victim.key)
        return removed

    def __len__(self) -> int:
        return len(self._items)


if __name__ == "__main__":
    now = [0.0]
    cache = SemanticCache(ttl=10.0, similarity_threshold=0.95, max_items=3, clock=lambda: now[0])
    print("新增:", cache.put("hello world", "v1"))
    print("去重:", cache.put("hello world!", "v2"))
    print("查询:", cache.lookup("hello world"))
    now[0] = 20.0
    print("清理:", cache.cleanup(), "剩余:", len(cache))
