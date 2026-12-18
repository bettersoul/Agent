"""
流式响应缓存分块写入与过期删除
Auto-generated module skeleton.
"""

"""流式响应缓存分块写入与过期删除，日期标记 2026-12-19。"""
from __future__ import annotations

import time
from typing import Callable, Dict, Iterator, List, Optional


class StreamCache:
    """按 key 缓存流式响应, 支持分块写入、读取与过期删除。

    - 写入: append(key, chunk) 追加分块, finish(key) 标记流结束。
    - 读取: iter_chunks(key) 逐个产出分块; snapshot(key) 返回当前全量。
    - 过期: 以 last_touch 时间判定, purge() 清理过期条目。
    """

    def __init__(self, ttl: float = 30.0, clock: Callable[[], float] = time.monotonic) -> None:
        self.ttl = ttl
        self._clock = clock
        self._chunks: Dict[str, List[str]] = {}
        self._touched: Dict[str, float] = {}
        self._done: Dict[str, bool] = {}

    def append(self, key: str, chunk: str) -> None:
        """向指定 key 追加一个响应分块。"""
        self._chunks.setdefault(key, []).append(chunk)
        self._touched[key] = self._clock()
        self._done.setdefault(key, False)

    def finish(self, key: str) -> None:
        """标记该 key 的流式响应写入完成。"""
        if key in self._chunks:
            self._done[key] = True
            self._touched[key] = self._clock()

    def snapshot(self, key: str) -> Optional[str]:
        """返回当前已写入的全量文本, 不存在或已过期返回 None。"""
        self.purge()
        if key not in self._chunks:
            return None
        return "".join(self._chunks[key])

    def iter_chunks(self, key: str) -> Iterator[str]:
        """逐个产出分块, 便于下游流式消费。"""
        self.purge()
        for chunk in self._chunks.get(key, []):
            yield chunk

    def is_done(self, key: str) -> bool:
        """判断该 key 的响应是否已写完。"""
        return self._done.get(key, False)

    def purge(self) -> int:
        """删除所有超时条目, 返回被删除的 key 数量。"""
        now = self._clock()
        expired = [k for k, t in self._touched.items() if now - t > self.ttl]
        for k in expired:
            self._chunks.pop(k, None)
            self._touched.pop(k, None)
            self._done.pop(k, None)
        return len(expired)

    def __len__(self) -> int:
        return len(self._chunks)


if __name__ == "__main__":
    now = [0.0]
    cache = StreamCache(ttl=10.0, clock=lambda: now[0])

    cache.append("req-1", "Hel")
    cache.append("req-1", "lo, ")
    cache.append("req-1", "world")
    cache.finish("req-1")

    print("chunks:", list(cache.iter_chunks("req-1")))
    print("snapshot:", cache.snapshot("req-1"))
    print("done:", cache.is_done("req-1"), "len:", len(cache))

    now[0] = 11.0
    print("expired count:", cache.purge())
    print("after purge:", cache.snapshot("req-1"), "len:", len(cache))
