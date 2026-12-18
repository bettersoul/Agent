"""
LLM 会话缓存按 TTL 自动清理工具
Auto-generated module skeleton.
"""

"""LLM 会话缓存按 TTL 自动清理工具 (2026-12-18)。"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Optional

Clock = Callable[[], float]


@dataclass
class CacheEntry:
    """单条会话缓存记录。"""

    session_id: str
    value: Any
    created_at: float
    ttl: float
    expire_at: float


class SessionCache:
    """带 TTL 的 LLM 会话缓存，支持惰性读取与批量过期清理。"""

    def __init__(self, default_ttl: float = 300.0, clock: Clock = time.monotonic) -> None:
        """初始化缓存；default_ttl 为默认生存秒数，clock 可替换以便测试。"""
        self._entries: Dict[str, CacheEntry] = {}
        self.default_ttl = default_ttl
        self._clock = clock
        self._hits = 0
        self._misses = 0
        self._expired_count = 0

    def put(self, session_id: str, value: Any, ttl: Optional[float] = None) -> CacheEntry:
        """写入或覆盖会话缓存，ttl 为空时使用默认值。"""
        now = self._clock()
        entry_ttl = self.default_ttl if ttl is None else ttl
        entry = CacheEntry(session_id, value, now, entry_ttl, now + entry_ttl)
        self._entries[session_id] = entry
        return entry

    def get(self, session_id: str) -> Optional[Any]:
        """读取缓存；命中过期项时删除并返回 None。"""
        entry = self._entries.get(session_id)
        if entry is None:
            self._misses += 1
            return None
        if self._is_expired(entry):
            del self._entries[session_id]
            self._expired_count += 1
            self._misses += 1
            return None
        self._hits += 1
        return entry.value

    def purge(self) -> int:
        """清理所有已过期的会话缓存项，返回被清理的数量。"""
        expired = [sid for sid, e in self._entries.items() if self._is_expired(e)]
        for sid in expired:
            del self._entries[sid]
        self._expired_count += len(expired)
        return len(expired)

    def _is_expired(self, entry: CacheEntry) -> bool:
        """判断记录是否已过期。"""
        return self._clock() >= entry.expire_at

    def stats(self) -> Dict[str, int]:
        """返回命中、未命中、过期清理等统计信息。"""
        return {
            "size": len(self._entries),
            "hits": self._hits,
            "misses": self._misses,
            "expired_total": self._expired_count,
        }


if __name__ == "__main__":
    fake_now = [0.0]
    cache = SessionCache(default_ttl=2.0, clock=lambda: fake_now[0])
    cache.put("s1", {"turns": 3}, ttl=1.0)
    cache.put("s2", {"turns": 1})
    print("t0 s1:", cache.get("s1"), "s2:", cache.get("s2"))
    fake_now[0] = 1.5
    print("t1.5 s1:", cache.get("s1"))
    print("purged:", cache.purge(), "stats:", cache.stats())
    fake_now[0] = 3.0
    print("t3 s2:", cache.get("s2"), "stats:", cache.stats())
