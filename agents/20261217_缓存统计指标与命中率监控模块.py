"""
缓存统计指标与命中率监控模块
Auto-generated module skeleton.
"""

"""缓存统计指标与命中率监控模块. 日期: 2026-12-17."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Tuple


@dataclass
class CacheStats:
    """按缓存键聚合的命中/未命中统计, 提供命中率与快照能力."""

    hits: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    misses: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    evictions: Dict[str, int] = field(default_factory=lambda: defaultdict(int))

    def record_hit(self, key: str) -> None:
        """记录一次缓存命中."""
        self.hits[key] += 1

    def record_miss(self, key: str) -> None:
        """记录一次缓存未命中."""
        self.misses[key] += 1

    def record_eviction(self, key: str) -> None:
        """记录一次缓存淘汰."""
        self.evictions[key] += 1

    def hit_rate(self, key: str) -> float:
        """返回指定键的命中率, 无访问时返回 0.0."""
        total = self.hits[key] + self.misses[key]
        return self.hits[key] / total if total else 0.0

    def overall_hit_rate(self) -> float:
        """返回全局命中率."""
        total_hits = sum(self.hits.values())
        total = total_hits + sum(self.misses.values())
        return total_hits / total if total else 0.0

    def snapshot(self) -> List[Tuple[str, int, int, int, float]]:
        """返回 (键, 命中, 未命中, 淘汰, 命中率) 的有序列表."""
        keys = set(self.hits) | set(self.misses) | set(self.evictions)
        return [
            (k, self.hits[k], self.misses[k], self.evictions[k], self.hit_rate(k))
            for k in sorted(keys)
        ]

    def reset(self) -> None:
        """清空全部统计."""
        self.hits.clear()
        self.misses.clear()
        self.evictions.clear()


class HitRateMonitor:
    """带告警阈值的命中率监控器, 定期检查是否低于健康线."""

    def __init__(self, stats: CacheStats, threshold: float = 0.8) -> None:
        self.stats = stats
        self.threshold = threshold

    def check(self) -> List[str]:
        """返回命中率低于阈值的键列表."""
        return [
            k for k, _, _, _, rate in self.stats.snapshot()
            if rate < self.threshold and (self.stats.hits[k] + self.stats.misses[k]) > 0
        ]

    def report(self) -> str:
        """生成可读的监控报告文本."""
        lines = [f"overall_hit_rate={self.stats.overall_hit_rate():.2%}"]
        for k, h, m, e, r in self.stats.snapshot():
            lines.append(f"{k}: hit={h} miss={m} evict={e} rate={r:.2%}")
        low = self.check()
        if low:
            lines.append("alert: " + ", ".join(low))
        return "\n".join(lines)


def demo() -> None:
    """演示统计与命中率监控流程."""
    stats = CacheStats()
    for k in ["user:1", "user:1", "user:2", "user:3", "user:2"]:
        (stats.record_hit if k == "user:1" else stats.record_miss)(k)
    stats.record_eviction("user:3")
    monitor = HitRateMonitor(stats, threshold=0.5)
    print(monitor.report())
    stats.reset()
    assert stats.overall_hit_rate() == 0.0


if __name__ == "__main__":
    demo()
