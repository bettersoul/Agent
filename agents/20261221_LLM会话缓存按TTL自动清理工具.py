"""
LLM 会话缓存按 TTL 自动清理工具
Auto-generated module skeleton.
"""

"""LLM 会话缓存 TTL 自动清理工具。

日期标记: 2026-12-21
仅依赖标准库，可独立导入运行。
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Optional


@dataclass
class CacheEntry:
    """单条会话缓存记录。"""

    session_id: str
    value: Any
    created_at: float
    ttl: float
    last_access: float = field(default_factory=time.time)

    def is_expired(self, now: Optional[float] = None) -> bool:
        """判断条目是否已过期（基于创建时间 + TTL）。"""
        current = time.time() if now is None else now
        return current - self.created_at >= self.ttl

    def remaining(self, now: Optional[float] = None) -> float:
        """返回剩余存活秒数，已过期则返回 0。"""
        current = time.time() if now is None else now
        return max(0.0, self.ttl - (current - self.created_at))


class SessionCache:
    """带 TTL 的 LLM 会话缓存，支持惰性读取与按需清理。"""

    def __init__(
        self,
        default_ttl: float = 300.0,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.default_ttl = default_ttl
        self._clock = clock
        self._store: Dict[str, CacheEntry] = {}
        self._evicted: int = 0

    def put(self, session_id: str, value: Any, ttl: Optional[float] = None) -> None:
        """写入或覆盖会话缓存，ttl 缺省使用默认值。"""
        now = self._clock()
        self._store[session_id] = CacheEntry(
            session_id=session_id,
            value=value,
            created_at=now,
            ttl=self.default_ttl if ttl is None else ttl,
            last_access=now,
        )

    def get(self, session_id: str) -> Optional[Any]:
        """读取会话缓存；过期则惰性删除并返回 None。"""
        entry = self._store.get(session_id)
        if entry is None:
            return None
        now = self._clock()
        if entry.is_expired(now):
            self._store.pop(session_id, None)
            self._evicted += 1
            return None
        self._store[session_id] = CacheEntry(
            session_id=entry.session_id,
            value=entry.value,
            created_at=entry.created_at,
            ttl=entry.ttl,
            last_access=now,
        )
        return entry.value

    def cleanup(self) -> int:
        """主动清理所有已过期条目，返回清理数量。"""
        now = self._clock()
        expired = [sid for sid, e in self._store.items() if e.is_expired(now)]
        for sid in expired:
            self._store.pop(sid, None)
        self._evicted += len(expired)
        return len(expired)

    def stats(self) -> Dict[str, int]:
        """返回缓存规模与累计淘汰数量。"""
        return {"size": len(self._store), "evicted": self._evicted}


if __name__ == '__main__':
    fake_now = [1000.0]
    clock = lambda: fake_now[0]
    cache = SessionCache(default_ttl=10.0, clock=clock)

    cache.put("s1", {"prompt": "hello"}, ttl=5.0)
    cache.put("s2", {"prompt": "world"})

    print("s1 读取:", cache.get("s1"))
    fake_now[0] += 6.0
    print("s1 过期后读取:", cache.get("s1"))
    print("主动清理数量:", cache.cleanup())
    fake_now[0] += 5.0
    print("s2 过期后读取:", cache.get("s2"))
    print("统计:", cache.stats())
