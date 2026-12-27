"""
LLM 会话缓存按 TTL 自动清理工具
Auto-generated module skeleton.
"""

"""LLM 会话缓存按 TTL 自动清理工具 (2026-12-28)."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class CacheEntry:
    """单条会话缓存条目。"""
    key: str
    value: Any
    created_at: float
    ttl: float

    @property
    def expires_at(self) -> float:
        return self.created_at + self.ttl

    def is_expired(self, now: Optional[float] = None) -> bool:
        return (now if now is not None else time.time()) >= self.expires_at


class TTLCache:
    """带过期清理能力的 LLM 会话缓存。

    支持按 TTL 判断过期、惰性读取与主动批量清理，并可注册清理回调。
    """

    def __init__(self, default_ttl: float = 300.0, clock: Callable[[], float] = time.time) -> None:
        self._default_ttl = default_ttl
        self._clock = clock
        self._store: Dict[str, CacheEntry] = {}
        self._on_evict: List[Callable[[CacheEntry], None]] = []

    def add_evict_listener(self, fn: Callable[[CacheEntry], None]) -> None:
        """注册条目过期/移除时的回调。"""
        self._on_evict.append(fn)

    def set(self, key: str, value: Any, ttl: Optional[float] = None) -> CacheEntry:
        """写入或覆盖缓存，返回条目对象。"""
        entry = CacheEntry(key, value, self._clock(), ttl if ttl is not None else self._default_ttl)
        self._store[key] = entry
        return entry

    def get(self, key: str) -> Optional[Any]:
        """读取缓存，若已过期则移除并返回 None。"""
        entry = self._store.get(key)
        if entry is None:
            return None
        if entry.is_expired(self._clock()):
            self._evict(key)
            return None
        return entry.value

    def _evict(self, key: str) -> None:
        entry = self._store.pop(key, None)
        if entry is not None:
            for cb in self._on_evict:
                cb(entry)

    def purge_expired(self) -> int:
        """清理所有过期条目，返回清理数量。"""
        now = self._clock()
        expired = [k for k, e in self._store.items() if e.is_expired(now)]
        for k in expired:
            self._evict(k)
        return len(expired)

    def __len__(self) -> int:
        return len(self._store)


def _demo() -> None:
    """演示入口：使用可控时钟验证 TTL 过期与清理。"""
    now = [1000.0]
    cache = TTLCache(default_ttl=10.0, clock=lambda: now[0])
    cache.add_evict_listener(lambda e: print(f"[evict] {e.key} 已过期移除"))

    cache.set("sess-a", {"messages": 3})
    cache.set("sess-b", {"messages": 5}, ttl=5.0)
    print("初始长度:", len(cache), "| sess-a:", cache.get("sess-a"))

    now[0] += 6.0
    print("+6s 后清理数量:", cache.purge_expired(), "| sess-b:", cache.get("sess-b"))
    print("剩余长度:", len(cache))

    now[0] += 5.0
    print("+11s 后 sess-a:", cache.get("sess-a"), "| 剩余长度:", len(cache))


if __name__ == '__main__':
    _demo()
