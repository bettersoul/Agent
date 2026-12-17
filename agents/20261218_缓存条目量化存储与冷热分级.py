"""
缓存条目量化存储与冷热分级
Auto-generated module skeleton.
"""

# cache_tier.py
"""缓存条目量化存储与冷热分级（2026-12-18）。"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class Entry:
    key: str
    value: str
    score: int = 0
    hot: bool = False


class TieredCache:
    """按访问频次量化分级：score >= threshold 为热条目，否则为冷条目。"""

    def __init__(self, threshold: int = 3, capacity: int = 8) -> None:
        self.threshold = threshold
        self.capacity = capacity
        self._data: Dict[str, Entry] = {}

    def get(self, key: str) -> Optional[str]:
        e = self._data.get(key)
        if e is None:
            return None
        e.score += 1
        e.hot = e.score >= self.threshold
        return e.value

    def put(self, key: str, value: str) -> None:
        self._data[key] = Entry(key, value, 0, False)
        if len(self._data) > self.capacity:
            victim = min(self._data.values(), key=lambda x: (x.hot, x.score))
            del self._data[victim.key]

    def tiers(self) -> Dict[str, List[str]]:
        hot = [k for k, e in self._data.items() if e.hot]
        cold = [k for k, e in self._data.items() if not e.hot]
        return {"hot": hot, "cold": cold}

    def stats(self) -> Dict[str, int]:
        return {"size": len(self._data),
                "hot": sum(e.hot for e in self._data.values())}


if __name__ == '__main__':
    c = TieredCache(threshold=2, capacity=4)
    for i in range(4):
        c.put(f"k{i}", f"v{i}")
    for _ in range(3):
        c.get("k0")
    c.get("k1")
    print("tiers:", c.tiers())
    print("stats:", c.stats())
