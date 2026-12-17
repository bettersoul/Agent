"""
LLM 会话缓存按 TTL 自动清理工具
Auto-generated module skeleton.
"""

"""LLM session cache with TTL-based auto eviction. 2026-12-17."""
from __future__ import annotations

import time
import threading
from dataclasses import dataclass, field
from typing import Dict, Optional


@dataclass
class CacheEntry:
    """A single cached session payload with expiry timestamp."""
    value: str
    expires_at: float
    hits: int = 0


class SessionCache:
    """Thread-safe TTL cache for LLM conversation sessions.

    Entries expire lazily on access and are swept in bulk by ``sweep()``
    or by the optional background janitor thread.
    """

    def __init__(self, default_ttl: float = 300.0, max_entries: int = 1024) -> None:
        self.default_ttl = default_ttl
        self.max_entries = max_entries
        self._data: Dict[str, CacheEntry] = {}
        self._lock = threading.RLock()

    def put(self, key: str, value: str, ttl: Optional[float] = None) -> None:
        """Store ``value`` under ``key`` with an optional per-entry TTL."""
        now = time.monotonic()
        expires = now + (self.default_ttl if ttl is None else ttl)
        with self._lock:
            if key not in self._data and len(self._data) >= self.max_entries:
                self._evict_oldest()
            self._data[key] = CacheEntry(value=value, expires_at=expires)

    def get(self, key: str) -> Optional[str]:
        """Return a live value or ``None`` if missing/expired."""
        with self._lock:
            entry = self._data.get(key)
            if entry is None:
                return None
            if entry.expires_at <= time.monotonic():
                del self._data[key]
                return None
            entry.hits += 1
            return entry.value

    def sweep(self) -> int:
        """Remove all expired entries; return the number removed."""
        now = time.monotonic()
        with self._lock:
            stale = [k for k, e in self._data.items() if e.expires_at <= now]
            for k in stale:
                del self._data[k]
            return len(stale)

    def _evict_oldest(self) -> None:
        oldest = min(self._data, key=lambda k: self._data[k].expires_at)
        del self._data[oldest]

    def stats(self) -> Dict[str, int]:
        """Return live entry count and total recorded hits."""
        with self._lock:
            return {"entries": len(self._data),
                    "hits": sum(e.hits for e in self._data.values())}


def start_janitor(cache: SessionCache, interval: float = 60.0) -> threading.Thread:
    """Start a daemon thread that periodically sweeps ``cache``."""
    def _loop() -> None:
        while True:
            time.sleep(interval)
            removed = cache.sweep()
            if removed:
                print(f"[janitor] swept {removed} expired session(s)")
    t = threading.Thread(target=_loop, daemon=True, name="session-cache-janitor")
    t.start()
    return t


if __name__ == "__main__":
    cache = SessionCache(default_ttl=1.0, max_entries=4)
    cache.put("sess:1", "hello", ttl=0.05)
    cache.put("sess:2", "world", ttl=5.0)
    cache.put("sess:1", "hello-again", ttl=0.05)
    time.sleep(0.1)
    print("get expired:", cache.get("sess:1"))
    print("get live   :", cache.get("sess:2"))
    print("swept      :", cache.sweep())
    print("stats      :", cache.stats())
    start_janitor(cache, interval=0.2)
    time.sleep(0.3)
