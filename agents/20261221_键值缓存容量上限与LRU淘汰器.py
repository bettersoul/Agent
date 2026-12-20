"""
键值缓存容量上限与 LRU 淘汰器
Auto-generated module skeleton.
"""

from collections import OrderedDict
from typing import Optional, Generic, TypeVar

K = TypeVar("K")
V = TypeVar("V")


class LRUCache(Generic[K, V]):
    """基于 OrderedDict 的 LRU 键值缓存，容量满时淘汰最久未使用的键。

    参数:
        capacity: 缓存容量上限，必须为正整数。
    """

    def __init__(self, capacity: int) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self._capacity: int = capacity
        self._store: "OrderedDict[K, V]" = OrderedDict()
        self.evictions: int = 0

    def get(self, key: K) -> Optional[V]:
        """读取键对应的值；命中时将该键标记为最近使用。"""
        if key not in self._store:
            return None
        self._store.move_to_end(key)
        return self._store[key]

    def put(self, key: K, value: V) -> None:
        """写入键值；容量超限时淘汰最久未使用的条目。"""
        if key in self._store:
            self._store.move_to_end(key)
        self._store[key] = value
        while len(self._store) > self._capacity:
            self._store.popitem(last=False)
            self.evictions += 1

    def __len__(self) -> int:
        return len(self._store)

    def __contains__(self, key: K) -> bool:
        return key in self._store


if __name__ == "__main__":
    cache: LRUCache[str, int] = LRUCache(3)
    for k, v in (("a", 1), ("b", 2), ("c", 3)):
        cache.put(k, v)
    _ = cache.get("a")            # a 变为最近使用
    cache.put("d", 4)             # 淘汰最久未使用的 b
    print("len:", len(cache), "b in cache:", "b" in cache, "evictions:", cache.evictions)
