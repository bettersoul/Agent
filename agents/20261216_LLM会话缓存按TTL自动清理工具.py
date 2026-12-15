"""
LLM 会话缓存按 TTL 自动清理工具
Auto-generated module skeleton.
"""

# -*- coding: utf-8 -*-
"""LLM 会话缓存按 TTL 自动清理工具（2026-12-16）。"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

Clock = Callable[[], float]


@dataclass
class CacheEntry:
    """单条会话缓存记录。"""
    key: str
    value: Any
    created_at: float
    ttl: float
    hits: int = 0

    def is_expired(self, now: float) -> bool:
        """判断记录是否已超过 TTL。"""
        return now - self.created_at >= self.ttl


class TTLCache:
    """带 TTL 的会话缓存，支持按过期时间自动清理与惰性淘汰。"""

    def __init__(self, default_ttl: float = 300.0, clock: Clock = time.monotonic) -> None:
        """初始化缓存；default_ttl 单位为秒，clock 便于测试注入。"""
        self._default_ttl = default_ttl
        self._clock = clock
        self._store: Dict[str, CacheEntry] = {}

    def set(self, key: str, value: Any, ttl: Optional[float] = None) -> None:
        """写入或覆盖缓存项。"""
        self._store[key] = CacheEntry(
            key=key, value=value, created_at=self._clock(),
            ttl=self._default_ttl if ttl is None else ttl,
        )

    def get(self, key: str) -> Optional[Any]:
        """读取缓存；若已过期则删除并返回 None。"""
        entry = self._store.get(key)
        if entry is None:
            return None
        if entry.is_expired(self._clock()):
            self._store.pop(key, None)
            return None
        entry.hits += 1
        return entry.value

    def purge_expired(self) -> List[str]:
        """主动清理所有过期项，返回被移除的 key 列表。"""
        now = self._clock()
        expired = [k for k, e in self._store.items() if e.is_expired(now)]
        for k in expired:
            self._store.pop(k, None)
        return expired

    def stats(self) -> Dict[str, Any]:
        """返回当前缓存条目数与累计命中数。"""
        return {"entries": len(self._store),
                "hits": sum(e.hits for e in self._store.values())}


if __name__ == '__main__':
    now = [0.0]
    cache = TTLCache(default_ttl=10.0, clock=lambda: now[0])
    cache.set("sess-1", "hello")
    cache.set("sess-2", "world", ttl=5.0)
    now[0] = 6.0
    print("get sess-2:", cache.get("sess-2"))
    print("purged:", cache.purge_expired())
    print("get sess-1:", cache.get("sess-1"))
    print("stats:", cache.stats())
