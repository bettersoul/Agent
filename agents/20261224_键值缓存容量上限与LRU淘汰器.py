"""
键值缓存容量上限与 LRU 淘汰器
Auto-generated module skeleton.
"""

"""键值缓存容量上限与 LRU 淘汰器（2026-12-24）。"""
from collections import OrderedDict
from typing import Any, Dict, Optional, Tuple


class LRUCache:
    """带容量上限的 LRU 键值缓存，超限时淘汰最久未使用的条目。

    Args:
        capacity: 缓存最大条目数，必须为正整数。
    """

    def __init__(self, capacity: int) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self._capacity: int = capacity
        self._store: "OrderedDict[str, Any]" = OrderedDict()
        self.evictions: int = 0

    def get(self, key: str, default: Any = None) -> Any:
        """读取键；命中时刷新其最近使用顺序，未命中返回 default。"""
        if key not in self._store:
            return default
        self._store.move_to_end(key)
        return self._store[key]

    def put(self, key: str, value: Any) -> Optional[Tuple[str, Any]]:
        """写入键值；若发生淘汰，返回被淘汰的 (key, value)，否则返回 None。"""
        evicted: Optional[Tuple[str, Any]] = None
        if key in self._store:
            self._store.move_to_end(key)
        self._store[key] = value
        if len(self._store) > self._capacity:
            evicted = self._store.popitem(last=False)
            self.evictions += 1
        return evicted

    def size(self) -> int:
        """当前条目数。"""
        return len(self._store)

    def keys(self) -> Tuple[str, ...]:
        """按从最久未使用到最新的顺序返回键。"""
        return tuple(self._store.keys())

    def snapshot(self) -> Dict[str, Any]:
        """返回当前缓存的浅拷贝视图。"""
        return dict(self._store)


if __name__ == "__main__":
    cache = LRUCache(capacity=3)
    for k, v in [("a", 1), ("b", 2), ("c", 3)]:
        cache.put(k, v)
    cache.get("a")  # 刷新 a，使其变为最新
    print("keys after get(a):", cache.keys())
    evicted = cache.put("d", 4)
    print("evicted:", evicted, "| keys:", cache.keys(), "| size:", cache.size())
    print("get(missing):", cache.get("b", default="MISS"))
    print("snapshot:", cache.snapshot(), "| evictions:", cache.evictions)
