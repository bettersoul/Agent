"""
RAG 检索增强的 Agent 知识检索器
Auto-generated module skeleton.
"""

"""RAG 检索增强的 Agent 知识检索器，日期标记 2026-12-15。"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Tuple


def call_llm(prompt: str) -> str:
    """占位 LLM 调用接口。"""
    return f"[LLM] 基于上下文的回答：{prompt[:40]}"


@dataclass
class Document:
    """知识文档条目。"""
    doc_id: str
    text: str
    embedding: List[float] = field(default_factory=list)


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    """计算余弦相似度。"""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


class RagKnowledgeRetriever:
    """RAG 检索增强的 Agent 知识检索器。

    维护向量索引，按查询检索 Top-K 文档并拼接上下文供 LLM 生成回答。
    """

    def __init__(self, top_k: int = 3) -> None:
        self.top_k: int = top_k
        self._docs: Dict[str, Document] = {}
        self._embed_cache: Dict[str, List[float]] = {}

    def _embed(self, text: str) -> List[float]:
        """占位向量化接口，结果缓存在内存中。"""
        if text not in self._embed_cache:
            self._embed_cache[text] = [float((hash(text + str(i)) % 1000) / 1000.0) for i in range(8)]
        return self._embed_cache[text]

    def add_document(self, doc: Document) -> None:
        """加入文档并生成向量。"""
        if not doc.embedding:
            doc.embedding = self._embed(doc.text)
        self._docs[doc.doc_id] = doc

    def add_texts(self, items: Sequence[Tuple[str, str]]) -> None:
        """批量加入 (doc_id, text) 条目。"""
        for doc_id, text in items:
            self.add_document(Document(doc_id=doc_id, text=text))

    def retrieve(self, query: str, top_k: int | None = None) -> List[Tuple[Document, float]]:
        """检索与查询最相关的文档。"""
        k = top_k or self.top_k
        qv = self._embed(query)
        scored = [(d, _cosine(qv, d.embedding)) for d in self._docs.values()]
        scored.sort(key=lambda pair: pair[1], reverse=True)
        return scored[:k]

    def answer(self, query: str) -> str:
        """检索上下文并调用 LLM 生成回答。"""
        hits = self.retrieve(query)
        context = "\n".join(f"[{d.doc_id}] {d.text}" for d, _ in hits)
        prompt = f"问题：{query}\n上下文：\n{context}"
        return call_llm(prompt)


if __name__ == "__main__":
    rag = RagKnowledgeRetriever(top_k=2)
    rag.add_texts([
        ("d1", "RAG 通过检索外部知识增强生成质量。"),
        ("d2", "Agent 可以调用工具完成多步任务。"),
        ("d3", "向量数据库用于存储和相似度检索。"),
    ])
    for doc, score in rag.retrieve("如何用向量检索增强生成"):
        print(f"{doc.doc_id} score={score:.3f}")
    print(rag.answer("RAG 是什么？"))
