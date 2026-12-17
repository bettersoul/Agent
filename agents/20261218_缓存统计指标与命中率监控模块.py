"""
缓存统计指标与命中率监控模块
Auto-generated module skeleton.
"""

"""Cache metrics and hit-rate monitoring module (2026-12-18)."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Tuple


@dataclass
class CacheMetrics:
    """统计单个缓存命名空间的命中/未命中与延迟指标。

    使用方式::

        m = CacheMetrics("user_profile")
        m.record_hit(latency_ms=1.2)
        m.record_miss(latency_ms=3.5)
        print(m.hit_rate(), m.as_dict())
    """

    name: str
    hits: int = 0
    misses: int = 0
    evictions: int = 0
    sets: int = 0
    total_hit_latency_ms: float = 0.0
    total_miss_latency_ms: float = 0.0
    buckets: Dict[int, Tuple[int, int]] = field(default_factory=dict)  # ts->(hits,misses)

    def record_hit(self, latency_ms: float = 0.0) -> None:
        """记录一次缓存命中及其耗时（毫秒）。"""
        self.hits += 1
        self.total_hit_latency_ms += max(latency_ms, 0.0)
        self._bucket(time.time())[0] += 1

    def record_miss(self, latency_ms: float = 0.0) -> None:
        """记录一次缓存未命中及其回源耗时（毫秒）。"""
        self.misses += 1
        self.total_miss_latency_ms += max(latency_ms, 0.0)
        self._bucket(time.time())[1] += 1

    def record_set(self) -> None:
        """记录一次写入操作。"""
        self.sets += 1

    def record_eviction(self, count: int = 1) -> None:
        """记录淘汰数量。"""
        self.evictions += max(count, 0)

    def _bucket(self, ts: float) -> List[int]:
        key = int(ts // 60)
        cell = self.buckets.get(key)
        if cell is None:
            cell = [0, 0]
            self.buckets[key] = (key, cell)  # type: ignore[assignment]
        return cell  # type: ignore[return-value]

    @property
    def lookups(self) -> int:
        """总查询次数（命中 + 未命中）。"""
        return self.hits + self.misses

    def hit_rate(self) -> float:
        """命中率，范围为 [0.0, 1.0]；无查询时返回 0.0。"""
        return self.hits / self.lookups if self.lookups else 0.0

    def avg_latency_ms(self, hit: bool) -> float:
        """指定类型（命中/未命中）的平均耗时。"""
        n, total = (self.hits, self.total_hit_latency_ms) if hit else (
            self.misses, self.total_miss_latency_ms)
        return total / n if n else 0.0

    def recent_hit_rate(self, window_minutes: int = 5) -> float:
        """最近 N 分钟滑动窗口内的命中率。"""
        cutoff = int(time.time() // 60) - window_minutes
        h = m = 0
        for key, cell in self.buckets.items():
            if key >= cutoff:
                h += cell[0]
                m += cell[1]
        return h / (h + m) if (h + m) else 0.0

    def as_dict(self) -> Dict[str, float | int]:
        """导出为可序列化的指标字典。"""
        return {
            "name": self.name,
            "hits": self.hits,
            "misses": self.misses,
            "sets": self.sets,
            "evictions": self.evictions,
            "hit_rate": round(self.hit_rate(), 4),
            "avg_hit_latency_ms": round(self.avg_latency_ms(True), 3),
            "avg_miss_latency_ms": round(self.avg_latency_ms(False), 3),
        }


class MetricsRegistry:
    """集中管理多个 CacheMetrics 实例，并支持汇总与告警判断。"""

    def __init__(self, alert_threshold: float = 0.8) -> None:
        self._metrics: Dict[str, CacheMetrics] = {}
        self.alert_threshold = alert_threshold

    def get(self, name: str) -> CacheMetrics:
        """获取或创建指定名称的指标对象。"""
        if name not in self._metrics:
            self._metrics[name] = CacheMetrics(name)
        return self._metrics[name]

    def summary(self) -> List[Dict[str, float | int]]:
        """返回所有命名空间的指标汇总列表。"""
        return [m.as_dict() for m in self._metrics.values()]

    def low_hit_rate_names(self) -> Iterable[str]:
        """返回命中率低于告警阈值的命名空间名称。"""
        return [n for n, m in self._metrics.items()
                if m.lookups >= 10 and m.hit_rate() < self.alert_threshold]


if __name__ == "__main__":
    reg = MetricsRegistry(alert_threshold=0.8)
    profile = reg.get("user_profile")
    for i in range(12):
        if i % 5 == 0:
            profile.record_miss(latency_ms=4.0 + i * 0.1)
        else:
            profile.record_hit(latency_ms=0.8 + i * 0.05)
        profile.record_set()
    profile.record_eviction(3)
    reg.get("doc_chunk").record_hit(0.5)
    reg.get("doc_chunk").record_miss(2.0)

    for row in reg.summary():
        print(row)
    print("low hit-rate caches:", list(reg.low_hit_rate_names()))
