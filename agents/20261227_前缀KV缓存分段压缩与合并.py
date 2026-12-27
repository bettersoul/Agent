"""
前缀 KV 缓存分段压缩与合并
Auto-generated module skeleton.
"""

"""前缀 KV 缓存分段压缩与合并模块，日期 2026-12-27。"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import hashlib


@dataclass(frozen=True)
class KVSegment:
    """表示一段可压缩的前缀 KV 缓存片段。"""
    start: int
    end: int
    data: Tuple[float, ...]
    ref_count: int = 1

    @property
    def length(self) -> int:
        return self.end - self.start

    def digest(self) -> str:
        """基于区间与内容生成稳定摘要，用于去重。"""
        raw = f"{self.start}:{self.end}:" + ",".join(f"{v:.4f}" for v in self.data)
        return hashlib.sha1(raw.encode()).hexdigest()


@dataclass
class PrefixKVCache:
    """按 token 区间管理前缀 KV 缓存，支持分段压缩与相邻合并。"""
    segments: Dict[Tuple[int, int], KVSegment] = field(default_factory=dict)
    max_segments: int = 64

    def put(self, start: int, end: int, data: Tuple[float, ...]) -> KVSegment:
        """写入一个区间片段，相同区间复用已有片段并递增引用计数。"""
        if start >= end:
            raise ValueError("start must be less than end")
        key = (start, end)
        existing = self.segments.get(key)
        if existing is not None:
            self.segments[key] = KVSegment(start, end, existing.data, existing.ref_count + 1)
            return self.segments[key]
        seg = KVSegment(start, end, tuple(data))
        self.segments[key] = seg
        if len(self.segments) > self.max_segments:
            self._compact()
        return seg

    def _compact(self) -> None:
        """超过容量时压缩：丢弃引用计数最低的片段。"""
        ordered = sorted(self.segments.values(), key=lambda s: (s.ref_count, s.length))
        drop = ordered[0]
        self.segments.pop((drop.start, drop.end), None)

    def merge_adjacent(self) -> List[KVSegment]:
        """合并首尾相接的片段，返回合并后的片段列表。"""
        items = sorted(self.segments.values(), key=lambda s: s.start)
        merged: List[KVSegment] = []
        for seg in items:
            if merged and merged[-1].end == seg.start:
                prev = merged[-1]
                merged[-1] = KVSegment(prev.start, seg.end, prev.data + seg.data)
            else:
                merged.append(seg)
        self.segments = {(s.start, s.end): s for s in merged}
        return merged

    def lookup(self, start: int, end: int) -> Optional[KVSegment]:
        """精确查找区间片段。"""
        return self.segments.get((start, end))

    def total_length(self) -> int:
        return sum(s.length for s in self.segments.values())


if __name__ == "__main__":
    cache = PrefixKVCache(max_segments=8)
    cache.put(0, 4, (1.0, 2.0, 3.0, 4.0))
    cache.put(4, 8, (5.0, 6.0, 7.0, 8.0))
    cache.put(0, 4, (1.0, 2.0, 3.0, 4.0))  # 复用，ref_count 递增
    print("存储片段:", len(cache.segments), "总长度:", cache.total_length())
    merged = cache.merge_adjacent()
    for seg in merged:
        print(f"合并片段 [{seg.start},{seg.end}) len={seg.length} digest={seg.digest()[:8]}")
    print("合并后总长度:", cache.total_length())
