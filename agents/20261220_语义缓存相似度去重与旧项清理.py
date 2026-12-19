"""
语义缓存相似度去重与旧项清理
Auto-generated module skeleton.
"""

"""语义缓存相似度去重与旧项清理模块 (2026-12-20)。"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Tuple


@dataclass
class CacheItem:
    """缓存条目。"""
    key: str
    vector: List[float]
    value: str
    created_at: float = field(default_factory=time.time)
    hits: int = 0


class SemanticCache:
    """基于向量相似度的语义缓存，支持近重复去重与过期清理。

    Args:
        similarity_threshold: 余弦相似度阈值，超过则视为重复。
        ttl: 条目存活秒数，超过则视为过期。
        embed: 文本到向量的映射函数。
    """

    def __init__(self, similarity_threshold: float = 0.92, ttl: float = 3600.0,
                 embed: Callable[[str], List[float]] | None = None) -> None:
        self.similarity_threshold = similarity_threshold
        self.ttl = ttl
        self.embed = embed or self._default_embed
        self._items: Dict[str, CacheItem] = {}

    @staticmethod
    def _default_embed(text: str) -> List[float]:
        """占位向量化：字符频率的简易稀疏表示，仅用于演示。"""
        dim = 64
        vec = [0.0] * dim
        for ch in text.lower():
            vec[ord(ch) % dim] += 1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    @staticmethod
    def _cosine(a: List[float], b: List[float]) -> float:
        """计算余弦相似度。"""
        dot = sum(x * y for x, y in zip(a, b))
        na = math.sqrt(sum(x * x for x in a)) or 1.0
        nb = math.sqrt(sum(y * y for y in b)) or 1.0
        return dot / (na * nb)

    def put(self, prompt: str, value: str) -> str:
        """写入缓存；若命中近重复条目则合并返回该条目 key，否则新增。"""
        self.cleanup()
        vec = self.embed(prompt)
        for key, item in self._items.items():
            if self._cosine(vec, item.vector) >= self.similarity_threshold:
                item.value = value
                item.hits += 1
                return key
        key = f"k{len(self._items)}_{int(time.time() * 1000)}"
        self._items[key] = CacheItem(key=key, vector=vec, value=value)
        return key

    def get(self, prompt: str) -> Tuple[str | None, str | None]:
        """查询缓存，返回 (key, value)，未命中返回 (None, None)。"""
        self.cleanup()
        vec = self.embed(prompt)
        best: CacheItem | None = None
        best_sim = -1.0
        for item in self._items.values():
            sim = self._cosine(vec, item.vector)
            if sim >= self.similarity_threshold and sim > best_sim:
                best, best_sim = item, sim
        if best is None:
            return None, None
        best.hits += 1
        return best.key, best.value

    def cleanup(self) -> List[str]:
        """删除过期条目，返回被清理的 key 列表。"""
        now = time.time()
        expired = [k for k, it in self._items.items() if now - it.created_at > self.ttl]
        for k in expired:
            del self._items[k]
        return expired

    def stats(self) -> Dict[str, int]:
        """返回缓存条目与命中统计。"""
        return {"size": len(self._items), "hits": sum(i.hits for i in self._items.values())}


if __name__ == "__main__":
    cache = SemanticCache(similarity_threshold=0.9, ttl=0.05)
    k1 = cache.put("what is the weather in paris", "sunny")
    k2 = cache.put("what is the weather in paris?", "sunny, 22C")  # 近重复，合并
    print("key1:", k1, "key2:", k2, "size:", cache.stats())
    print("get:", cache.get("weather in paris"))
    time.sleep(0.1)
    print("expired:", cache.cleanup(), "stats:", cache.stats())
