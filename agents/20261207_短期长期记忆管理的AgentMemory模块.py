"""
短期/长期记忆管理的 Agent Memory 模块
Auto-generated module skeleton.
"""

"""Agent Memory 模块：短期/长期记忆管理（2026-12-07）"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class MemoryItem:
    """单条记忆条目。"""
    content: str
    importance: float = 0.5  # 0~1，越高越容易被提升为长期记忆
    use_count: int = 0


class AgentMemory:
    """管理 Agent 的短期记忆与长期记忆。

    短期记忆保存最近交互，容量受限；当条目被频繁使用或重要性高时，
    通过 consolidate() 提升到长期记忆。长期记忆按 key 去重存储。
    """

    def __init__(self, short_capacity: int = 5, promote_threshold: float = 0.7) -> None:
        self.short_capacity = short_capacity
        self.promote_threshold = promote_threshold
        self.short_term: List[MemoryItem] = []
        self.long_term: Dict[str, MemoryItem] = {}

    def remember(self, content: str, importance: float = 0.5) -> None:
        """写入短期记忆，超出容量时丢弃最旧的低重要性条目。"""
        self.short_term.append(MemoryItem(content, importance))
        if len(self.short_term) > self.short_capacity:
            self.short_term.sort(key=lambda i: (i.importance, -i.use_count), reverse=True)
            self.short_term.pop()

    def recall(self, query: str) -> Optional[str]:
        """按关键词检索，优先长期记忆，命中则累计使用次数。"""
        for item in self.long_term.values():
            if query in item.content:
                item.use_count += 1
                return item.content
        for item in reversed(self.short_term):
            if query in item.content:
                item.use_count += 1
                return item.content
        return None

    def consolidate(self) -> List[str]:
        """将短期记忆中高重要性或高频使用的条目提升到长期记忆。"""
        promoted: List[str] = []
        for item in self.short_term:
            score = item.importance + 0.1 * item.use_count
            if score >= self.promote_threshold:
                self.long_term[item.content] = item
                promoted.append(item.content)
        self.short_term = [i for i in self.short_term if i.content not in promoted]
        return promoted

    def stats(self) -> Dict[str, int]:
        """返回记忆规模统计。"""
        return {"short_term": len(self.short_term), "long_term": len(self.long_term)}


if __name__ == "__main__":
    mem = AgentMemory(short_capacity=3, promote_threshold=0.7)
    mem.remember("用户偏好简短回答", importance=0.9)
    mem.remember("当前任务：修复登录接口", importance=0.4)
    mem.remember("项目使用 FastAPI", importance=0.6)
    print("初次检索:", mem.recall("任务"))
    print("提升长期记忆:", mem.consolidate())
    print("再次检索:", mem.recall("FastAPI"))
    print("统计:", mem.stats())
