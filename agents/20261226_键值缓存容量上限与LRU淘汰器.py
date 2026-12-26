"""
键值缓存容量上限与 LRU 淘汰器
Auto-generated module skeleton.
"""

"""键值缓存容量上限与 LRU 淘汰器 (2026-12-26)。"""
from collections import OrderedDict
from typing import Any, Callable, Dict, Generic, Optional, TypeVar

K = TypeVar("K")
V = TypeVar("V")


class LRUCache(Generic[K, V]):
    """有容量上限的键值缓存，超限时按 LRU 淘汰最久未使用条目。

    线程安全由调用方保证（单线程使用）。所有读写操作都会刷新条目的最近使用顺序；
    读取不存在的键返回 None 且不修改缓存状态。
    """

    def __init__(self, capacity: int, on_evict: Optional[Callable[[K, V], None]] = None) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self._capacity: int = capacity
        self._data: "OrderedDict[K, V]" = OrderedDict()
        self._on_evict = on_evict
        self.hits: int = 0
        self.misses: int = 0
        self.evictions: int = 0

    @property
    def capacity(self) -> int:
        return self._capacity

    @property
    def size(self) -> int:
        return len(self._data)

    def get(self, key: K, default: Optional[V] = None) -> Optional[V]:
        """读取键并刷新其最近使用位置；未命中返回 default。"""
        if key not in self._data:
            self.misses += 1
            return default
        self._data.move_to_end(key)
        self.hits += 1
        return self._data[key]

    def put(self, key: K, value: V) -> None:
        """写入键值；若容量超限则淘汰最久未使用条目。"""
        if key in self._data:
            self._data.move_to_end(key)
            self._data[key] = value
            return
        while len(self._data) >= self._capacity:
            self._evict_one()
        self._data[key] = value

    def _evict_one(self) -> None:
        if not self._data:
            return
        old_key, old_val = self._data.popitem(last=False)
        self.evictions += 1
        if self._on_evict is not None:
            self._on_evict(old_key, old_val)

    def set_capacity(self, capacity: int) -> None:
        """动态调整容量，超出部分按 LRU 顺序连续淘汰。"""
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self._capacity = capacity
        while len(self._data) > self._capacity:
            self._evict_one()

    def keys(self) -> list[K]:
        """按最近使用顺序（旧->新）返回当前键列表。"""
        return list(self._data.keys())

    def snapshot(self) -> Dict[str, Any]:
        return {"capacity": self._capacity, "size": len(self._data),
                "hits": self.hits, "misses": self.misses, "evictions": self.evictions}


if __name__ == "__main__":
    evicted: list[tuple[str, int]] = []
    cache: LRUCache[str, int] = LRUCache(capacity=3, on_evict=lambda k, v: evicted.append((k, v)))
    for name, val in [("a", 1), ("b", 2), ("c", 3)]:
        cache.put(name, val)
    print("命中 a:", cache.get("a"), "| 当前顺序:", cache.keys())
    cache.put("d", 4)  # 应淘汰最久未使用的 b
    print("淘汰记录:", evicted, "| 当前顺序:", cache.keys())
    print("读取缺失键 z:", cache.get("z", -1), "| 统计:", cache.snapshot())
    cache.set_capacity(2)
    print("缩容后顺序:", cache.keys(), "| 淘汰记录:", evicted)
