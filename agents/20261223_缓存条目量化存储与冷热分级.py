"""
缓存条目量化存储与冷热分级
Auto-generated module skeleton.
"""

"""缓存条目量化存储与冷热分级模块。日期标记：2026-12-23。"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from typing import Any, Dict, Iterable, List, Optional


class Tier(IntEnum):
    """缓存冷热分级：数值越大越热。"""

    COLD = 0
    WARM = 1
    HOT = 2


@dataclass
class CacheEntry:
    """单条缓存记录，保存量化后的值、访问计数与分级。"""

    key: str
    quantized: int
    hits: int = 0
    tier: Tier = Tier.COLD

    def touch(self) -> None:
        """记录一次访问并提升热度分级。"""
        self.hits += 1
        if self.hits >= 5:
            self.tier = Tier.HOT
        elif self.hits >= 2:
            self.tier = Tier.WARM
        else:
            self.tier = Tier.COLD


class QuantizedCache:
    """按步长量化存储的缓存，支持冷热分级与分级淘汰。

    量化规则：value // step 取整，读回时还原为 (q + 0.5) * step，
    用于在精度可控的前提下压缩存储。
    """

    def __init__(self, step: float = 0.01, max_entries: int = 128) -> None:
        self.step = step
        self.max_entries = max_entries
        self._entries: Dict[str, CacheEntry] = {}

    @property
    def entries(self) -> Iterable[CacheEntry]:
        """返回全部缓存条目。"""
        return self._entries.values()

    def put(self, key: str, value: float) -> CacheEntry:
        """写入并量化一个值，必要时按热度淘汰条目。"""
        if key not in self._entries and len(self._entries) >= self.max_entries:
            self.evict()
        entry = CacheEntry(key=key, quantized=int(value / self.step))
        entry.touch()
        self._entries[key] = entry
        return entry

    def get(self, key: str) -> Optional[float]:
        """读取缓存值并提升热度，未命中返回 None。"""
        entry = self._entries.get(key)
        if entry is None:
            return None
        entry.touch()
        return (entry.quantized + 0.5) * self.step

    def evict(self) -> Optional[str]:
        """淘汰最冷且访问最少的条目，返回被淘汰的 key。"""
        if not self._entries:
            return None
        victim = min(self._entries.values(), key=lambda e: (e.tier, e.hits))
        del self._entries[victim.key]
        return victim.key

    def tier_summary(self) -> Dict[str, int]:
        """统计各热度分级的条目数量。"""
        summary = {tier.name: 0 for tier in Tier}
        for entry in self._entries.values():
            summary[entry.tier.name] += 1
        return summary

    def hot_keys(self) -> List[str]:
        """返回当前处于 HOT 分级的 key 列表。"""
        return [e.key for e in self._entries.values() if e.tier is Tier.HOT]


if __name__ == '__main__':
    cache = QuantizedCache(step=0.05, max_entries=8)
    for i in range(6):
        cache.put(f"k{i}", i * 1.234)
    for _ in range(6):
        cache.get("k3")
    cache.get("k5")
    print("tier summary:", cache.tier_summary())
    print("hot keys:", cache.hot_keys())
    print("read k3:", cache.get("k3"))
    print("evicted:", cache.evict())
    print("remaining:", sorted(e.key for e in cache.entries))
