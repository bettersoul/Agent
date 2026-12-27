"""
流式响应缓存分块写入与过期删除
Auto-generated module skeleton.
"""

"""流式响应缓存分块写入与过期删除模块（2026-12-28）。"""
from __future__ import annotations

import time
from typing import Dict, List, Optional, Tuple


class StreamingCache:
    """按分块追加写入的流式缓存，支持 TTL 过期与惰性删除。

    key -> (chunks 列表, 过期时间戳)；写入按 chunk 顺序追加，
    读取时校验过期，过期条目由 sweep() 或读取时惰性清理。
    """

    def __init__(self, default_ttl: float = 60.0) -> None:
        self._default_ttl: float = default_ttl
        self._store: Dict[str, Tuple[List[bytes], float]] = {}

    def append_chunk(self, key: str, chunk: bytes, ttl: Optional[float] = None) -> int:
        """向指定 key 追加一个分块，返回当前已写入的分块数量。"""
        now = time.time()
        if key in self._store:
            chunks, expire = self._store[key]
            if expire <= now:
                chunks, expire = [], now + (ttl if ttl is not None else self._default_ttl)
        else:
            chunks, expire = [], now + (ttl if ttl is not None else self._default_ttl)
        chunks.append(chunk)
        if ttl is not None:
            expire = now + ttl
        self._store[key] = (chunks, expire)
        return len(chunks)

    def read(self, key: str) -> Optional[bytes]:
        """读取并拼接全部缓存分块；key 不存在或已过期时返回 None。"""
        entry = self._store.get(key)
        if entry is None:
            return None
        chunks, expire = entry
        if expire <= time.time():
            del self._store[key]
            return None
        return b"".join(chunks)

    def sweep(self) -> List[str]:
        """批量清理所有过期 key，返回被删除的 key 列表。"""
        now = time.time()
        expired = [k for k, (_, exp) in self._store.items() if exp <= now]
        for k in expired:
            del self._store[k]
        return expired

    def __len__(self) -> int:
        return len(self._store)


if __name__ == "__main__":
    cache = StreamingCache(default_ttl=0.2)
    assert cache.append_chunk("resp-1", b"hello ") == 1
    assert cache.append_chunk("resp-1", b"stream") == 2
    assert cache.read("resp-1") == b"hello stream"
    assert cache.read("missing") is None
    time.sleep(0.25)
    assert cache.read("resp-1") is None
    assert len(cache) == 0
    cache.append_chunk("resp-2", b"a", ttl=0.1)
    cache.append_chunk("resp-3", b"b", ttl=5.0)
    time.sleep(0.15)
    assert cache.sweep() == ["resp-2"]
    assert len(cache) == 1
    print("StreamingCache demo passed.")
