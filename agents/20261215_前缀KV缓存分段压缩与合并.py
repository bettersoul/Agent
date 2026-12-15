"""
前缀 KV 缓存分段压缩与合并
Auto-generated module skeleton.
"""

"""前缀 KV 缓存的分段压缩与合并工具，用于降低多轮对话长前缀的内存占用。"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

# 工具描述，日期标记 2026-12-15
_DATE_TAG = "2026-12-15"


@dataclass
class KVCacheSegment:
    """一个 KV 缓存分段：保存前缀 token 的摘要与压缩后的张量块。"""

    prefix_hash: str
    token_count: int
    payload: bytes
    ref_count: int = 1


class PrefixKVCacheCompressor:
    """前缀 KV 缓存的分段压缩、去重与合并管理器。

    前缀被切分为固定大小的分段，每个分段按其 token 内容做哈希去重；
    相同前缀的分段只保留一份 payload，通过引用计数管理生命周期。
    """

    def __init__(self, segment_size: int = 512, keep_ratio: float = 0.5) -> None:
        if segment_size <= 0:
            raise ValueError("segment_size must be positive")
        if not 0.0 < keep_ratio <= 1.0:
            raise ValueError("keep_ratio must be in (0, 1]")
        self.segment_size = segment_size
        self.keep_ratio = keep_ratio
        self._segments: Dict[str, KVCacheSegment] = {}
        self._prefix_index: Dict[str, List[str]] = {}

    # ------------------------------------------------------------------ #
    # 分段与压缩
    # ------------------------------------------------------------------ #
    def compress_prefix(self, prefix_id: str, tokens: List[int], raw_kv: bytes) -> List[str]:
        """将前缀按 segment_size 切分并压缩，返回各分段的哈希键列表。"""
        if not tokens:
            self._prefix_index[prefix_id] = []
            return []
        keys: List[str] = []
        for start in range(0, len(tokens), self.segment_size):
            chunk = tokens[start:start + self.segment_size]
            key = self._hash_chunk(chunk, raw_kv[start:start + self.segment_size * 4])
            keys.append(key)
            self._register(key, len(chunk), self._quantize(raw_kv, start))
        self._prefix_index[prefix_id] = keys
        return keys

    def _hash_chunk(self, chunk: List[int], raw_slice: bytes) -> str:
        digest = hashlib.blake2b(digest_size=16)
        digest.update((",".join(map(str, chunk))).encode())
        digest.update(raw_slice)
        return digest.hexdigest()

    def _quantize(self, raw_kv: bytes, start: int) -> bytes:
        """按 keep_ratio 截断尾部，模拟低精度 KV 压缩。"""
        window = raw_kv[start:start + self.segment_size * 4]
        keep = max(1, int(len(window) * self.keep_ratio))
        return window[:keep]

    def _register(self, key: str, token_count: int, payload: bytes) -> None:
        existing = self._segments.get(key)
        if existing is None:
            self._segments[key] = KVCacheSegment(key, token_count, payload)
        else:
            existing.ref_count += 1

    # ------------------------------------------------------------------ #
    # 合并与回收
    # ------------------------------------------------------------------ #
    def merge_prefixes(self, prefix_ids: List[str]) -> List[str]:
        """合并多个前缀，返回去重后的分段键序列（保持首次出现顺序）。"""
        merged: List[str] = []
        seen: set[str] = set()
        for pid in prefix_ids:
            for key in self._prefix_index.get(pid, []):
                if key not in seen:
                    seen.add(key)
                    merged.append(key)
        return merged

    def release_prefix(self, prefix_id: str) -> int:
        """释放前缀引用，返回被真正删除的分段数量。"""
        removed = 0
        for key in self._prefix_index.pop(prefix_id, []):
            seg = self._segments.get(key)
            if seg is None:
                continue
            seg.ref_count -= 1
            if seg.ref_count <= 0:
                del self._segments[key]
                removed += 1
        return removed

    def stats(self) -> Tuple[int, int]:
        """返回 (存活分段数, 压缩后总字节数)。"""
        return len(self._segments), sum(len(s.payload) for s in self._segments.values())


if __name__ == "__main__":
    comp = PrefixKVCacheCompressor(segment_size=4, keep_ratio=0.5)
    shared = [1, 2, 3, 4, 5, 6, 7, 8]
    raw = bytes(range(64))
    comp.compress_prefix("p1", shared, raw)
    comp.compress_prefix("p2", shared, raw)  # 与 p1 共享分段
    comp.compress_prefix("p3", shared + [9, 10], raw)
    merged = comp.merge_prefixes(["p1", "p2", "p3"])
    print("merged keys:", merged)
    print("stats before release:", comp.stats())
    print("removed:", comp.release_prefix("p1"), comp.release_prefix("p2"))
    print("stats after release:", comp.stats())
