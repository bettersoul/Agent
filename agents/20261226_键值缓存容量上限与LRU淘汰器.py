"""
键值缓存容量上限与 LRU 淘汰器
Auto-generated module skeleton.
"""

"""键值缓存容量上限与 LRU 淘汰器 (2026-12-26)。"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Any, Callable, Iterator, Optional


@dataclass
class CacheEntry:
    """单条缓存项，记录键、值以及最近一次访问序号。"""
    key: str
    value: Any
    last_used: int = 0


class LRUCache:
    """带容量上限的键值缓存，超出容量时按最近最少使用（LRU）淘汰。

    内部使用 OrderedDict 维护访问顺序：最左为最近最少使用项。
    所有读写操作都会将对应键移动到最右端。
    """

    def __init__(self, capacity: int, on_evict: Optional[Callable[[str, Any], None]] = None) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self._capacity: int = capacity
        self._store: OrderedDict[str, CacheEntry] = OrderedDict()
        self._clock: int = 0
        self._hits: int = 0
        self._misses: int = 0
        self._evictions: int = 0
        self._on_evict = on_evict

    @property
    def capacity(self) -> int:
        return self._capacity

    def __len__(self) -> int:
        return len(self._store)

    def __contains__(self, key: str) -> bool:
        return key in self._store

    def _touch(self, key: str) -> CacheEntry:
        entry = self._store[key]
        self._clock += 1
        entry.last_used = self._clock
        self._store.move_to_end(key)
        return entry

    def get(self, key: str, default: Any = None) -> Any:
        """读取键值；命中则刷新 LRU 顺序，否则返回 default。"""
        if key in self._store:
            self._hits += 1
            return self._touch(key).value
        self._misses += 1
        return default

    def put(self, key: str, value: Any) -> None:
        """写入键值；容量已满时淘汰最久未使用的项。"""
        if key in self._store:
            self._store[key].value = value
            self._touch(key)
            return
        if len(self._store) >= self._capacity:
            self._evict_one()
        self._clock += 1
        self._store[key] = CacheEntry(key=key, value=value, last_used=self._clock)

    def _evict_one(self) -> None:
        old_key, old_entry = self._store.popitem(last=False)
        self._evictions += 1
        if self._on_evict is not None:
            self._on_evict(old_key, old_entry.value)

    def keys(self) -> Iterator[str]:
        """按 LRU→MRU 顺序返回键。"""
        return iter(self._store.keys())

    def stats(self) -> dict[str, int]:
        return {
            "size": len(self._store),
            "capacity": self._capacity,
            "hits": self._hits,
            "misses": self._misses,
            "evictions": self._evictions,
        }

    def clear(self) -> None:
        self._store.clear()


if __name__ == "__main__":
    evicted: list[tuple[str, Any]] = []
    cache = LRUCache(capacity=3, on_evict=lambda k, v: evicted.append((k, v)))
    for k, v in [("a", 1), ("b", 2), ("c", 3)]:
        cache.put(k, v)
    assert cache.get("a") == 1          # 命中，a 变为最近使用
    cache.put("d", 4)                    # 淘汰最久未使用的 b
    print("keys:", list(cache.keys()))
    print("evicted:", evicted)
    print("stats:", cache.stats())
