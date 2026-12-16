"""
键值缓存容量上限与 LRU 淘汰器
Auto-generated module skeleton.
"""

"""键值缓存容量上限与 LRU 淘汰器 (2026-12-16)。"""
from __future__ import annotations

from collections import OrderedDict
from typing import Any, Optional


class LRUCache:
    """带容量上限与 LRU 淘汰策略的键值缓存。

    容量为 0 时禁用缓存：写入被丢弃，读取恒为 None。
    通过 ``OrderedDict`` 维护访问顺序，淘汰最久未使用的条目。
    """

    def __init__(self, capacity: int) -> None:
        if capacity < 0:
            raise ValueError("capacity must be >= 0")
        self._capacity: int = capacity
        self._store: OrderedDict[Any, Any] = OrderedDict()
        self.evictions: int = 0

    @property
    def capacity(self) -> int:
        """返回容量上限。"""
        return self._capacity

    def __len__(self) -> int:
        return len(self._store)

    def __contains__(self, key: Any) -> bool:
        return key in self._store

    def get(self, key: Any) -> Optional[Any]:
        """读取键值；命中时刷新其访问顺序，未命中返回 None。"""
        if key not in self._store:
            return None
        self._store.move_to_end(key)
        return self._store[key]

    def put(self, key: Any, value: Any) -> Optional[Any]:
        """写入键值；若超容量则淘汰最久未使用的条目，返回被淘汰的键。"""
        if self._capacity == 0:
            return None
        if key in self._store:
            self._store.move_to_end(key)
            self._store[key] = value
            return None
        self._store[key] = value
        if len(self._store) > self._capacity:
            evicted_key, _ = self._store.popitem(last=False)
            self.evictions += 1
            return evicted_key
        return None

    def pop(self, key: Any, default: Any = None) -> Any:
        """删除指定键并返回其值，不存在时返回 default。"""
        return self._store.pop(key, default)

    def clear(self) -> None:
        """清空缓存内容。"""
        self._store.clear()

    def keys(self) -> list[Any]:
        """返回当前键列表，按从最久未使用到最近使用排序。"""
        return list(self._store.keys())


if __name__ == '__main__':
    cache: LRUCache = LRUCache(3)
    for k in ("a", "b", "c"):
        cache.put(k, k.upper())
    print("keys:", cache.keys(), "len:", len(cache))

    print("get a ->", cache.get("a"))
    print("put d evicts ->", cache.put("d", "D"))
    print("keys:", cache.keys(), "evictions:", cache.evictions)
    print("get b ->", cache.get("b"))
    print("b in cache:", "b" in cache, "pop a ->", cache.pop("a"))
    cache.clear()
    print("after clear len:", len(cache))
