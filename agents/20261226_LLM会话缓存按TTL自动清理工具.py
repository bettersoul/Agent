"""
LLM 会话缓存按 TTL 自动清理工具
Auto-generated module skeleton.
"""

"""LLM 会话缓存按 TTL 自动清理工具 (2026-12-26)."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Optional


@dataclass
class SessionEntry:
    """单个会话缓存条目。"""
    session_id: str
    payload: Any
    created_at: float
    ttl: float

    def expired(self, now: float) -> bool:
        """判断条目在给定时间点是否过期。"""
        return now - self.created_at >= self.ttl


class SessionCache:
    """带 TTL 的 LLM 会话缓存，可自动清理过期条目。"""

    def __init__(self, default_ttl: float = 300.0, clock: Callable[[], float] = time.time) -> None:
        self._default_ttl = default_ttl
        self._clock = clock
        self._entries: Dict[str, SessionEntry] = {}

    def put(self, session_id: str, payload: Any, ttl: Optional[float] = None) -> None:
        """写入或刷新会话条目。"""
        self._entries[session_id] = SessionEntry(
            session_id=session_id,
            payload=payload,
            created_at=self._clock(),
            ttl=self._default_ttl if ttl is None else ttl,
        )

    def get(self, session_id: str) -> Optional[Any]:
        """读取会话条目；已过期则删除并返回 None。"""
        entry = self._entries.get(session_id)
        if entry is None:
            return None
        if entry.expired(self._clock()):
            del self._entries[session_id]
            return None
        return entry.payload

    def cleanup(self) -> int:
        """清理所有过期条目，返回清理数量。"""
        now = self._clock()
        expired = [sid for sid, e in self._entries.items() if e.expired(now)]
        for sid in expired:
            del self._entries[sid]
        return len(expired)

    def __len__(self) -> int:
        return len(self._entries)


if __name__ == '__main__':
    now = [1_000.0]
    cache = SessionCache(default_ttl=60.0, clock=lambda: now[0])
    cache.put('s1', {'role': 'user', 'text': 'hi'})
    cache.put('s2', {'role': 'user', 'text': 'yo'}, ttl=120.0)
    print('s1:', cache.get('s1'), '| size:', len(cache))
    now[0] += 75.0
    print('after 75s s1:', cache.get('s1'), '| s2:', cache.get('s2'))
    now[0] += 90.0
    print('cleaned:', cache.cleanup(), '| size:', len(cache))
