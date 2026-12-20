"""
LLM 会话缓存按 TTL 自动清理工具
Auto-generated module skeleton.
"""

"""LLM 会话缓存按 TTL 自动清理工具 (2026-12-20)."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple


@dataclass
class SessionEntry:
    """单条会话缓存记录。"""

    session_id: str
    payload: Dict[str, Any]
    created_at: float
    ttl: float
    hits: int = 0

    def is_expired(self, now: Optional[float] = None) -> bool:
        """判断该记录是否已超过 TTL。"""
        current = time.time() if now is None else now
        return current - self.created_at >= self.ttl

    def remaining(self, now: Optional[float] = None) -> float:
        """返回剩余存活秒数，已过期返回 0.0。"""
        current = time.time() if now is None else now
        return max(0.0, self.ttl - (current - self.created_at))


class SessionCache:
    """按 TTL 自动清理的 LLM 会话缓存。

    所有时间操作均通过注入的 `clock` 完成，便于测试。
    """

    def __init__(self, default_ttl: float = 300.0,
                 clock: Callable[[], float] = time.time) -> None:
        self.default_ttl = default_ttl
        self._clock = clock
        self._store: Dict[str, SessionEntry] = {}

    def put(self, session_id: str, payload: Dict[str, Any],
            ttl: Optional[float] = None) -> SessionEntry:
        """写入或覆盖一个会话，返回新条目。"""
        entry = SessionEntry(session_id, dict(payload), self._clock(),
                             self.default_ttl if ttl is None else ttl)
        self._store[session_id] = entry
        return entry

    def get(self, session_id: str) -> Optional[Dict[str, Any]]:
        """读取会话；命中则累加 hits，已过期则删除并返回 None。"""
        entry = self._store.get(session_id)
        if entry is None:
            return None
        if entry.is_expired(self._clock()):
            self._store.pop(session_id, None)
            return None
        entry.hits += 1
        return entry.payload

    def purge_expired(self) -> List[str]:
        """清理所有过期条目，返回被清理的 session_id 列表。"""
        now = self._clock()
        expired = [sid for sid, e in self._store.items() if e.is_expired(now)]
        for sid in expired:
            self._store.pop(sid, None)
        return expired

    def iter_alive(self) -> Iterator[Tuple[str, SessionEntry]]:
        """遍历尚未过期的条目（不触发写入）。"""
        now = self._clock()
        for sid, entry in list(self._store.items()):
            if not entry.is_expired(now):
                yield sid, entry

    def stats(self) -> Dict[str, Any]:
        """返回缓存规模与过期数量统计。"""
        self.purge_expired()
        return {"size": len(self._store),
                "hits": sum(e.hits for e in self._store.values())}


if __name__ == '__main__':
    fake_now = [1000.0]
    cache = SessionCache(default_ttl=30.0, clock=lambda: fake_now[0])
    cache.put("s1", {"prompt": "hi", "reply": "hello"})
    cache.put("s2", {"prompt": "calc", "reply": "42"}, ttl=5.0)
    print("get s1 ->", cache.get("s1"))
    fake_now[0] += 10.0
    print("purged ->", cache.purge_expired())
    print("get s2 ->", cache.get("s2"))
    fake_now[0] += 25.0
    print("get s1 ->", cache.get("s1"))
    print("stats ->", cache.stats())
