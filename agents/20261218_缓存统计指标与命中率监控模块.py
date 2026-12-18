"""
缓存统计指标与命中率监控模块
Auto-generated module skeleton.
"""

"""缓存统计指标与命中率监控模块 (2026-12-18)."""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Tuple


@dataclass
class CacheStatsSnapshot:
    """缓存统计快照。"""

    hits: int = 0
    misses: int = 0
    evictions: int = 0
    total_requests: int = 0
    hit_rate: float = 0.0
    miss_rate: float = 0.0
    avg_latency_ms: float = 0.0


class CacheMetrics:
    """线程安全的缓存指标收集器，支持命中率监控与告警回调。"""

    def __init__(self, name: str = "cache", alert_threshold: float = 0.5) -> None:
        self.name: str = name
        self.alert_threshold: float = alert_threshold
        self._lock = threading.Lock()
        self._hits: int = 0
        self._misses: int = 0
        self._evictions: int = 0
        self._latency_sum_ms: float = 0.0
        self._latency_count: int = 0
        self._alert_callbacks: List[Callable[[str, float], None]] = []

    def register_alert(self, callback: Callable[[str, float], None]) -> None:
        """注册命中率低于阈值时的告警回调。"""
        self._alert_callbacks.append(callback)

    def record_hit(self, latency_ms: float = 0.0) -> None:
        """记录一次命中。"""
        with self._lock:
            self._hits += 1
            self._latency_sum_ms += latency_ms
            self._latency_count += 1

    def record_miss(self, latency_ms: float = 0.0) -> None:
        """记录一次未命中。"""
        with self._lock:
            self._misses += 1
            self._latency_sum_ms += latency_ms
            self._latency_count += 1
            self._check_alert()

    def record_eviction(self, count: int = 1) -> None:
        """记录缓存淘汰次数。"""
        with self._lock:
            self._evictions += count

    def _check_alert(self) -> None:
        total = self._hits + self._misses
        if total >= 10:
            rate = self._hits / total
            if rate < self.alert_threshold:
                for cb in self._alert_callbacks:
                    cb(self.name, rate)

    def snapshot(self) -> CacheStatsSnapshot:
        """返回当前统计快照。"""
        with self._lock:
            total = self._hits + self._misses
            hit_rate = self._hits / total if total else 0.0
            avg_lat = self._latency_sum_ms / self._latency_count if self._latency_count else 0.0
            return CacheStatsSnapshot(
                hits=self._hits,
                misses=self._misses,
                evictions=self._evictions,
                total_requests=total,
                hit_rate=round(hit_rate, 4),
                miss_rate=round(1.0 - hit_rate, 4) if total else 0.0,
                avg_latency_ms=round(avg_lat, 3),
            )

    def reset(self) -> None:
        """重置所有指标。"""
        with self._lock:
            self._hits = self._misses = self._evictions = 0
            self._latency_sum_ms = 0.0
            self._latency_count = 0

    def format_report(self) -> str:
        """生成可读的统计报告字符串。"""
        s = self.snapshot()
        return (
            f"[{self.name}] hits={s.hits} misses={s.misses} evictions={s.evictions} "
            f"hit_rate={s.hit_rate:.2%} avg_latency={s.avg_latency_ms:.3f}ms"
        )


def _demo() -> None:
    metrics = CacheMetrics("demo-cache", alert_threshold=0.6)
    metrics.register_alert(lambda name, rate: print(f"ALERT: {name} hit rate low: {rate:.2%}"))
    for i in range(20):
        start = time.perf_counter()
        if i % 3 == 0:
            metrics.record_hit((time.perf_counter() - start) * 1000)
        else:
            metrics.record_miss((time.perf_counter() - start) * 1000)
    metrics.record_eviction(2)
    print(metrics.format_report())


if __name__ == '__main__':
    _demo()
