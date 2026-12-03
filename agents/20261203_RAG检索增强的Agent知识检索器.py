"""
RAG 检索增强的 Agent 知识检索器
Auto-generated module skeleton.
"""

"""RAG 检索增强的 Agent 知识检索器（2026-12-03）。"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Callable, Iterable, Sequence


def embed(text: str) -> list[float]:
    """占位 embedding 函数：按字符哈希生成稀疏向量。"""
    vec = [0.0] * 32
    for ch in text.lower():
        vec[ord(ch) % 32] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def llm_generate(prompt: str) -> str:
    """占位 LLM 调用。"""
    return f"[LLM] 基于以下上下文回答：{prompt[:80]}..."


@dataclass
class Document:
    """知识文档片段。"""
    doc_id: str
    content: str
    metadata: dict[str, str] = field(default_factory=dict)
    vector: list[float] = field(default_factory=list)


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


class RAGRetriever:
    """检索增强生成器：索引文档、召回相关片段并生成答案。"""

    def __init__(self, embed_fn: Callable[[str], list[float]] = embed) -> None:
        self._docs: list[Document] = []
        self._embed = embed_fn

    def add(self, doc_id: str, content: str, metadata: dict[str, str] | None = None) -> None:
        """添加文档并计算向量。"""
        self._docs.append(
            Document(doc_id, content, metadata or {}, self._embed(content))
        )

    def add_many(self, items: Iterable[tuple[str, str]]) -> None:
        """批量添加 (doc_id, content)。"""
        for doc_id, content in items:
            self.add(doc_id, content)

    def retrieve(self, query: str, top_k: int = 3) -> list[Document]:
        """按余弦相似度召回 top_k 文档。"""
        qv = self._embed(query)
        scored = sorted(
            self._docs, key=lambda d: _cosine(qv, d.vector), reverse=True
        )
        return scored[: max(1, top_k)]

    def _filter(self, docs: Sequence[Document], keywords: Sequence[str]) -> list[Document]:
        """关键词粗过滤，降低无关召回。"""
        if not keywords:
            return list(docs)
        pattern = re.compile("|".join(re.escape(k) for k in keywords), re.I)
        return [d for d in docs if pattern.search(d.content)]

    def answer(self, query: str, top_k: int = 3, keywords: Sequence[str] = ()) -> str:
        """检索并拼接上下文后调用 LLM 生成答案。"""
        hits = self._filter(self.retrieve(query, top_k), keywords)
        if not hits:
            return "[无相关知识]"
        context = "\n".join(f"- {d.content}" for d in hits)
        return llm_generate(f"问题：{query}\n上下文：\n{context}")


if __name__ == '__main__':
    rag = RAGRetriever()
    rag.add_many([
        ("d1", "Agent 通过工具调用完成任务规划。"),
        ("d2", "RAG 使用向量检索增强模型上下文。"),
        ("d3", "Python 标准库提供 math 与 re 模块。"),
    ])
    query = "RAG 如何增强上下文"
    print("召回：", [d.doc_id for d in rag.retrieve(query, 2)])
    print("答案：", rag.answer(query, 2, keywords=["检索", "RAG"]))
