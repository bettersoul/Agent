"""
缓存条目量化存储与冷热分级
Auto-generated module skeleton.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

# 2026-12-25
HOT_THRESHOLD = 5
WARM_THRESHOLD = 2


@dataclass
class CacheEntry:
    """缓存条目，保留原始值与量化后的存储值。"""
    key: str
    value: float
    hits: int = 0
    tier: str = "cold"

    def record_hit(self) -> None:
        self.hits += 1
        self.tier = ("hot" if self.hits >= HOT_THRESHOLD
                     else "warm" if self.hits >= WARM_THRESHOLD else "cold")

    def quantized(self, bits: int = 8) -> float:
        """按位宽对值做线性量化，返回近似值。"""
        levels = (1 << bits) - 1
        return round(self.value * levels) / levels


class TieredCache:
    """按访问热度进行冷热分级的缓存，量化减少存储开销。"""

    def __init__(self, bits: int = 8) -> None:
        self.bits = bits
        self._store: Dict[str, CacheEntry] = {}

    def put(self, key: str, value: float) -> CacheEntry:
        entry = CacheEntry(key=key, value=value)
        self._store[key] = entry
        return entry

    def get(self, key: str) -> float | None:
        entry = self._store.get(key)
        if entry is None:
            return None
        entry.record_hit()
        return entry.quantized(self.bits)

    def by_tier(self) -> Dict[str, List[str]]:
        result: Dict[str, List[str]] = {"hot": [], "warm": [], "cold": []}
        for key, entry in self._store.items():
            result[entry.tier].append(key)
        return result


if __name__ == "__main__":
    cache = TieredCache(bits=6)
    for k, v in (("a", 0.123), ("b", 0.987), ("c", 0.5)):
        cache.put(k, v)
    for _ in range(HOT_THRESHOLD):
        cache.get("a")
    for _ in range(WARM_THRESHOLD):
        cache.get("b")
    print(cache.by_tier())
    print("quantized a:", cache.get("a"))
