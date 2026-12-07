"""
短期/长期记忆管理的 Agent Memory 模块
Auto-generated module skeleton.
"""

"""Agent 短期/长期记忆管理模块 (2026-12-07)。"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List


@dataclass
class MemoryItem:
    """单条记忆条目。importance 决定晋升长期记忆的优先级。"""
    content: str
    importance: float = 0.5
    created: float = field(default_factory=time.time)
    hits: int = 0


class AgentMemory:
    """双系统记忆管理器：短期滑动窗口 + 长期重要性存储。

    - 短期记忆：容量受限的 FIFO 窗口，模拟当前上下文。
    - 长期记忆：按重要性保留，短期溢出或检索时热点晋升。
    - 检索：关键词命中 + 新旧加权，返回最相关记忆。
    """

    def __init__(self, short_limit: int = 5, long_limit: int = 50) -> None:
        self.short_limit = short_limit
        self.long_limit = long_limit
        self.short_term: List[MemoryItem] = []
        self.long_term: List[MemoryItem] = []

    def add(self, content: str, importance: float = 0.5) -> None:
        """写入短期记忆，溢出时按重要性决定是否晋升长期。"""
        item = MemoryItem(content, max(0.0, min(1.0, importance)))
        self.short_term.append(item)
        if len(self.short_term) > self.short_limit:
            oldest = self.short_term.pop(0)
            if oldest.importance >= 0.6:
                self._promote(oldest)

    def _promote(self, item: MemoryItem) -> None:
        """将条目写入长期记忆，超限时淘汰最低重要性条目。"""
        self.long_term.append(item)
        if len(self.long_term) > self.long_limit:
            self.long_term.sort(key=lambda m: (m.importance, m.created))
            self.long_term.pop(0)

    def retrieve(self, query: str, top_k: int = 3) -> List[str]:
        """跨两层记忆按关键词命中和重要性检索内容。"""
        tokens = [t for t in query.lower().split() if t]
        scored: List[tuple[float, MemoryItem]] = []
        for item in self.short_term + self.long_term:
            text = item.content.lower()
            hits = sum(1 for t in tokens if t in text)
            if hits:
                item.hits += 1
                score = hits * 0.7 + item.importance * 0.3
                scored.append((score, item))
        scored.sort(key=lambda p: (p[0], p[1].created), reverse=True)
        return [m.content for _, m in scored[:top_k]]

    def consolidate(self, summarizer: Callable[[List[str]], str]) -> None:
        """将短期记忆压缩为一条摘要并晋升长期。"""
        if not self.short_term:
            return
        summary = summarizer([m.content for m in self.short_term])
        self._promote(MemoryItem(f"[摘要] {summary}", importance=0.8))
        self.short_term.clear()


if __name__ == "__main__":
    mem = AgentMemory(short_limit=3, long_limit=5)
    mem.add("用户偏好使用 Python 编写脚本", 0.9)
    mem.add("部署目标是 Kubernetes 集群", 0.7)
    mem.add("临时对话：今天天气不错", 0.2)
    mem.add("需要为服务配置监控告警", 0.8)  # 溢出，高重要性条目晋升
    mem.add("数据库选用 PostgreSQL", 0.85)

    print("短期:", [m.content for m in mem.short_term])
    print("长期:", [m.content for m in mem.long_term])
    print("检索 'Python':", mem.retrieve("Python"))
    mem.consolidate(lambda xs: " / ".join(xs))
    print("合并后长期条数:", len(mem.long_term))
