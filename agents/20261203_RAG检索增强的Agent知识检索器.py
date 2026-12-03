"""
RAG 检索增强的 Agent 知识检索器
Auto-generated module skeleton.
"""

"""RAG 检索增强的 Agent 知识检索器 (2026-12-03)."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Sequence, Tuple

Embedder = Callable[[str], List[float]]


def _default_embedder(text: str) -> List[float]:
    """占位向量化函数：字符哈希构造 16 维向量。"""
    vec = [0.0] * 16
    for ch in text:
        vec[ord(ch) % 16] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


@dataclass
class Document:
    """知识库文档切片。"""

    doc_id: str
    text: str
    vector: List[float] = field(default_factory=list)


class RAGKnowledgeRetriever:
    """RAG 检索器：向量召回 + 关键词重排 + 上下文拼接，供 Agent 调用。"""

    def __init__(self, embedder: Embedder | None = None, top_k: int = 3) -> None:
        self.embedder = embedder or _default_embedder
        self.top_k = top_k
        self._docs: Dict[str, Document] = {}

    def add_documents(self, items: Sequence[Tuple[str, str]]) -> int:
        """写入 (doc_id, text) 列表，返回新增数量。"""
        added = 0
        for doc_id, text in items:
            if doc_id in self._docs:
                continue
            self._docs[doc_id] = Document(doc_id, text, self.embedder(text))
            added += 1
        return added

    def _score(self, query: str, qvec: List[float], doc: Document) -> float:
        """向量相似度为主，关键词命中做小幅加权。"""
        vec_score = _cosine(qvec, doc.vector)
        terms = [t for t in query.split() if t]
        hits = sum(1 for t in terms if t in doc.text)
        keyword_score = hits / len(terms) if terms else 0.0
        return 0.7 * vec_score + 0.3 * keyword_score

    def retrieve(self, query: str, top_k: int | None = None) -> List[Document]:
        """检索与 query 最相关的文档，按得分降序返回。"""
        if not self._docs:
            return []
        k = top_k or self.top_k
        qvec = self.embedder(query)
        ranked = sorted(
            self._docs.values(),
            key=lambda d: self._score(query, qvec, d),
            reverse=True,
        )
        return ranked[:k]

    def build_context(self, query: str, top_k: int | None = None) -> str:
        """召回文档并拼接为可注入 LLM 的上下文文本。"""
        docs = self.retrieve(query, top_k)
        if not docs:
            return ""
        blocks = [f"[{d.doc_id}] {d.text}" for d in docs]
        return "\n".join(blocks)


if __name__ == '__main__':
    kb = [
        ("d1", "RAG 通过向量检索为大模型补充外部知识"),
        ("d2", "Agent 使用工具调用完成多步任务规划"),
        ("d3", "向量数据库支持近似最近邻检索加速召回"),
    ]
    retriever = RAGKnowledgeRetriever(top_k=2)
    print("新增文档:", retriever.add_documents(kb))
    print("--- 上下文 ---")
    print(retriever.build_context("向量 检索 知识"))
