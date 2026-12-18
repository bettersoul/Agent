"""
键值缓存容量上限与 LRU 淘汰器
Auto-generated module skeleton.
"""

"""键值缓存容量上限与 LRU 淘汰器 (2026-12-18)."""

from collections import OrderedDict
from typing import Any, Callable, Dict, Optional, Tuple


class LRUBoundedCache:
    """带容量上限的 LRU 键值缓存，淘汰最久未使用的条目。

    支持自定义淘汰回调，便于在 Agent 框架中释放资源或记录指标。
    """

    def __init__(
        self,
        capacity: int,
        on_evict: Optional[Callable[[Any, Any], None]] = None,
    ) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self._capacity: int = capacity
        self._store: "OrderedDict[Any, Any]" = OrderedDict()
        self._on_evict = on_evict
        self.evictions: int = 0

    def get(self, key: Any, default: Any = None) -> Any:
        """读取键值并标记为最近使用；未命中返回 default。"""
        if key not in self._store:
            return default
        self._store.move_to_end(key)
        return self._store[key]

    def put(self, key: Any, value: Any) -> Optional[Tuple[Any, Any]]:
        """写入键值，超容时淘汰最久未使用项并返回被淘汰的 (key, value)。"""
        evicted: Optional[Tuple[Any, Any]] = None
        if key in self._store:
            self._store.move_to_end(key)
        self._store[key] = value
        if len(self._store) > self._capacity:
            evicted = self._store.popitem(last=False)
            self.evictions += 1
            if self._on_evict is not None:
                self._on_evict(*evicted)
        return evicted

    def pop(self, key: Any, default: Any = None) -> Any:
        """移除指定键并返回其值。"""
        return self._store.pop(key, default)

    def __len__(self) -> int:
        return len(self._store)

    def __contains__(self, key: Any) -> bool:
        return key in self._store

    def snapshot(self) -> Dict[Any, Any]:
        """返回当前缓存内容的浅拷贝，按新旧顺序排列。"""
        return dict(self._store)


if __name__ == "__main__":
    cache = LRUBoundedCache(3, on_evict=lambda k, v: print(f"evicted: {k}={v}"))
    for i in range(5):
        cache.put(f"k{i}", i)
    assert cache.get("k0") is None, "k0 should have been evicted"
    cache.put("k4", 4)
    cache.get("k2")
    cache.put("k5", 5)
    print("size:", len(cache), "evictions:", cache.evictions)
    print("snapshot:", cache.snapshot())
