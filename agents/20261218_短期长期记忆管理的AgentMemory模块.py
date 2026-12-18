"""
短期/长期记忆管理的 Agent Memory 模块
Auto-generated module skeleton.
"""

"""Agent Memory 模块：短期/长期记忆管理，日期标记 2026-12-18。"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple


@dataclass
class MemoryItem:
    """单条记忆条目。"""
    content: str
    importance: float = 0.5          # 0~1，越高越容易进入长期记忆
    created_at: float = field(default_factory=time.time)
    access_count: int = 0

    @property
    def score(self) -> float:
        """综合得分：重要度 + 访问频次 + 时效衰减。"""
        age_days = (time.time() - self.created_at) / 86400.0
        return self.importance + 0.1 * self.access_count - 0.05 * age_days


class AgentMemory:
    """管理 Agent 的短期记忆（滑动窗口）与长期记忆（持久化存储）。

    short-term: 固定容量队列，超出容量时按得分晋升到 long-term 或丢弃。
    long-term: 按 key 索引的字典，支持检索与召回。
    """

    def __init__(self, short_term_limit: int = 8, promote_threshold: float = 1.0,
                 store: Optional[Dict[str, MemoryItem]] = None) -> None:
        self.short_term_limit = short_term_limit
        self.promote_threshold = promote_threshold
        self.short_term: List[MemoryItem] = []
        self.long_term: Dict[str, MemoryItem] = store if store is not None else {}

    def add(self, key: str, content: str, importance: float = 0.5,
            persist: bool = False) -> MemoryItem:
        """写入记忆；persist=True 时直接进入长期记忆。"""
        item = MemoryItem(content=content, importance=importance)
        if persist:
            self._promote(key, item)
        else:
            self.short_term.append(item)
            self._trim()
        return item

    def _trim(self) -> None:
        """短期记忆超出容量时，按得分决定晋升或淘汰。"""
        while len(self.short_term) > self.short_term_limit:
            worst = min(self.short_term, key=lambda i: i.score)
            self.short_term.remove(worst)
            if worst.score >= self.promote_threshold:
                self._promote(worst.content[:32], worst)

    def _promote(self, key: str, item: MemoryItem) -> None:
        """晋升到长期记忆，合并同 key 条目。"""
        old = self.long_term.get(key)
        if old is None:
            self.long_term[key] = item
        else:
            old.importance = max(old.importance, item.importance)
            old.content = item.content
            old.access_count += 1

    def retrieve(self, query: str, top_k: int = 3) -> List[str]:
        """在短期+长期记忆中做关键词检索并返回最相关的记忆内容。"""
        pool: List[Tuple[str, MemoryItem]] = [(i.content, i) for i in self.short_term]
        pool += [(i.content, i) for i in self.long_term.values()]
        hits = [(c, i) for c, i in pool if query.lower() in c.lower()]
        hits.sort(key=lambda x: x[1].score, reverse=True)
        for _, item in hits[:top_k]:
            item.access_count += 1
        return [c for c, _ in hits[:top_k]]

    def consolidate(self, llm_fn: Optional[Callable[[List[str]], str]] = None) -> str:
        """压缩短期记忆为摘要；提供 llm_fn 时调用 LLM 生成摘要。"""
        texts = [i.content for i in self.short_term]
        if llm_fn is not None and texts:
            summary = llm_fn(texts)
        else:
            summary = " | ".join(texts[-3:])
        if summary:
            self._promote("summary_" + str(int(time.time())), MemoryItem(summary, importance=0.8))
        self.short_term.clear()
        return summary

    def snapshot(self) -> Dict[str, Any]:
        """导出记忆状态，便于持久化或调试。"""
        return {
            "short_term": [i.content for i in self.short_term],
            "long_term": {k: v.content for k, v in self.long_term.items()},
        }


if __name__ == "__main__":
    mem = AgentMemory(short_term_limit=3, promote_threshold=0.7)
    mem.add("u1", "用户喜欢喝拿铁", importance=0.9)
    mem.add("u2", "用户正在调试订单接口", importance=0.4)
    mem.add("u3", "接口返回 500 错误", importance=0.8)
    mem.add("u4", "用户要求明天提醒续费", importance=0.85)
    print("检索'用户':", mem.retrieve("用户"))
    summary = mem.consolidate(lambda xs: "摘要:" + ";".join(xs))
    print("摘要:", summary)
    print("快照:", mem.snapshot())
