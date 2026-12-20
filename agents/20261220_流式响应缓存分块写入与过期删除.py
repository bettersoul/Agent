"""
流式响应缓存分块写入与过期删除
Auto-generated module skeleton.
"""

"""流式响应缓存分块写入与过期删除（日期标记 2026-12-20）。

以「会话键 -> 分块列表」的形式缓存流式响应的增量分块，
支持按块写入、全量读取、TTL 过期清理与容量淘汰。
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class _Entry:
    """单个流式响应的缓存条目。"""

    chunks: List[str] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

    def append(self, chunk: str) -> None:
        self.chunks.append(chunk)
        self.updated_at = time.time()

    def text(self) -> str:
        return "".join(self.chunks)

    def expired(self, ttl: float, now: float) -> bool:
        return now - self.created_at >= ttl


class StreamCache:
    """流式响应分块缓存。

    线程安全由调用方保证；内部按插入顺序维护条目，便于 FIFO 淘汰。
    """

    def __init__(self, ttl: float = 30.0, max_entries: int = 128) -> None:
        """初始化缓存。

        :param ttl: 条目存活秒数，自创建起计算。
        :param max_entries: 最大条目数，超出时淘汰最旧条目。
        """
        self.ttl = ttl
        self.max_entries = max_entries
        self._store: Dict[str, _Entry] = {}

    def write_chunk(self, key: str, chunk: str) -> None:
        """向指定键追加一个响应分块，不存在则创建条目。"""
        if not chunk:
            return
        entry = self._store.get(key)
        if entry is None or entry.expired(self.ttl, time.time()):
            entry = _Entry()
            self._store[key] = entry
            self._evict()
        entry.append(chunk)

    def read(self, key: str) -> Optional[str]:
        """读取已缓存文本，条目不存在或已过期返回 None。"""
        entry = self._store.get(key)
        if entry is None:
            return None
        if entry.expired(self.ttl, time.time()):
            self._store.pop(key, None)
            return None
        return entry.text()

    def purge_expired(self, now: Optional[float] = None) -> int:
        """删除全部过期条目，返回删除数量。"""
        now = time.time() if now is None else now
        dead = [k for k, e in self._store.items() if e.expired(self.ttl, now)]
        for key in dead:
            self._store.pop(key, None)
        return len(dead)

    def _evict(self) -> None:
        """条目数超限时按插入顺序淘汰最旧条目。"""
        while len(self._store) > self.max_entries:
            oldest = next(iter(self._store))
            self._store.pop(oldest, None)

    def __len__(self) -> int:
        return len(self._store)


if __name__ == "__main__":
    cache = StreamCache(ttl=1.0, max_entries=2)
    for part in ("Hello, ", "stream", " world!"):
        cache.write_chunk("sess-1", part)
    print("sess-1:", cache.read("sess-1"))

    cache.write_chunk("sess-2", "tmp")
    cache.write_chunk("sess-3", "overflow")  # 触发 FIFO 淘汰
    print("sess-1 被淘汰:", cache.read("sess-1") is None)
    print("缓存条目数:", len(cache))

    time.sleep(1.1)
    print("过期清理数量:", cache.purge_expired(), "剩余:", len(cache))
