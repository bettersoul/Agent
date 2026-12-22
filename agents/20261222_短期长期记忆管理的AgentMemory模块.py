"""
短期/长期记忆管理的 Agent Memory 模块
Auto-generated module skeleton.
"""

"""短期/长期记忆管理模块 (Agent Memory)，日期标记 2026-12-22。"""
from __future__ import annotations
import json, time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

SummaryFn = Callable[[List[str]], str]


@dataclass
class MemoryItem:
    """一条记忆记录。"""
    content: str
    importance: float = 0.5
    ts: float = field(default_factory=time.time)


class AgentMemory:
    """双层记忆管理器：短期滑动窗口 + 长期持久化与摘要。"""

    def __init__(self, short_limit: int = 8, long_path: Optional[str] = None,
                 summarizer: Optional[SummaryFn] = None) -> None:
        self.short_limit = short_limit
        self.long_path = Path(long_path) if long_path else None
        self.summarizer = summarizer
        self.short_term: List[MemoryItem] = []
        self.long_term: List[MemoryItem] = []
        if self.long_path and self.long_path.exists():
            params = json.loads(self.long_path.read_text(encoding="utf-8"))
            self.long_term = [MemoryItem(**p) for p in params]

    def add(self, content: str, importance: float = 0.5) -> None:
        """写入一条记忆，短期超限时向长期迁移。"""
        self.short_term.append(MemoryItem(content=content, importance=importance))
        while len(self.short_term) > self.short_limit:
            item = self.short_term.pop(0)
            if item.importance >= 0.7:
                self.long_term.append(item)
        self._save()

    def recall(self, query: str, top_k: int = 3) -> List[MemoryItem]:
        """按关键词相关性召回长期记忆，并优先返回短期上下文。"""
        terms = [t for t in query.lower().split() if t]
        scored = sorted(
            (i for i in self.long_term if any(t in i.content.lower() for t in terms)),
            key=lambda i: (i.importance, i.ts), reverse=True,
        )
        return self.short_term[-2:] + scored[:top_k]

    def compress(self) -> Optional[str]:
        """将长期记忆压缩为摘要并回填短期记忆。"""
        if not self.long_term or not self.summarizer:
            return None
        summary = self.summarizer([i.content for i in self.long_term])
        self.long_term = [MemoryItem(content=summary, importance=0.9)]
        self.short_term.append(MemoryItem(content=f"[摘要] {summary}", importance=0.8))
        self._save()
        return summary

    def _save(self) -> None:
        if self.long_path:
            self.long_path.write_text(
                json.dumps([i.__dict__ for i in self.long_term], ensure_ascii=False, indent=2),
                encoding="utf-8",
            )


def _fake_summary(texts: List[str]) -> str:
    """占位 LLM 摘要函数。"""
    return " | ".join(t[:20] for t in texts[:3])


if __name__ == "__main__":
    mem = AgentMemory(short_limit=3, summarizer=_fake_summary)
    for i, txt in enumerate(["用户偏好深色界面", "查询订单 A123", "确认发货地址", "偏好深色界面"], 1):
        mem.add(txt, importance=0.8 if i % 2 else 0.4)
    print("短期记忆:", [i.content for i in mem.short_term])
    print("召回结果:", [i.content for i in mem.recall("界面 订单")])
    print("摘要:", mem.compress())
