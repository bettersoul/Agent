"""
RAG 检索增强的 Agent 知识检索器
Auto-generated module skeleton.
"""

# -*- coding: utf-8 -*-
"""RAG 检索增强的 Agent 知识检索器 (2026-12-24)。"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Sequence, Tuple


def _embed(text: str) -> List[float]:
    """占位 embedding 函数：按词频构造固定维度向量。"""
    dim = 16
    vec = [0.0] * dim
    for tok in re.findall(r"\w+", text.lower()):
        vec[hash(tok) % dim] += 1.0
    return vec


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    """余弦相似度。"""
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


def _llm(prompt: str) -> str:
    """占位 LLM 调用：真实环境替换为模型接口。"""
    return f"[answer] {prompt[:60]}"


@dataclass
class Document:
    """知识片段。"""
    doc_id: str
    text: str
    vector: List[float] = field(default_factory=list)


class RAGKnowledgeRetriever:
    """基于向量召回 + 重排 + 生成的 Agent 知识检索器。

    支持多路召回（向量 + 关键词）、Top-K 截断与上下文拼接。
    """

    def __init__(self, embedder: Callable[[str], List[float]] = _embed,
                 generator: Callable[[str], str] = _llm, top_k: int = 3) -> None:
        self._embedder = embedder
        self._generator = generator
        self._top_k = top_k
        self._docs: Dict[str, Document] = {}

    def add_documents(self, texts: Sequence[str]) -> int:
        """批量入库，返回新增条数。"""
        added = 0
        for i, text in enumerate(texts):
            doc_id = f"doc-{len(self._docs) + i}"
            self._docs[doc_id] = Document(doc_id, text, self._embedder(text))
            added += 1
        return added

    def _vector_recall(self, query: str) -> List[Tuple[str, float]]:
        qv = self._embedder(query)
        scored = [(d.doc_id, _cosine(qv, d.vector)) for d in self._docs.values()]
        return sorted(scored, key=lambda x: x[1], reverse=True)

    def _keyword_recall(self, query: str) -> List[Tuple[str, float]]:
        terms = set(re.findall(r"\w+", query.lower()))
        scored = []
        for d in self._docs.values():
            hit = len(terms & set(re.findall(r"\w+", d.text.lower())))
            scored.append((d.doc_id, hit / (len(terms) or 1)))
        return sorted(scored, key=lambda x: x[1], reverse=True)

    def retrieve(self, query: str, k: int | None = None) -> List[Document]:
        """融合两路召回结果，返回 Top-K 文档。"""
        k = k or self._top_k
        fused: Dict[str, float] = {}
        for ranking in (self._vector_recall(query), self._keyword_recall(query)):
            for rank, (doc_id, score) in enumerate(ranking):
                fused[doc_id] = fused.get(doc_id, 0.0) + score / (rank + 1)
        ordered = sorted(fused.items(), key=lambda x: x[1], reverse=True)
        return [self._docs[did] for did, _ in ordered[:k]]

    def answer(self, query: str, k: int | None = None) -> Dict[str, Any]:
        """检索并生成答案，返回上下文与结果。"""
        docs = self.retrieve(query, k)
        context = "\n".join(d.text for d in docs)
        prompt = f"问题: {query}\n上下文:\n{context}\n请回答:"
        return {"query": query, "context": context,
                "sources": [d.doc_id for d in docs],
                "answer": self._generator(prompt)}


if __name__ == "__main__":
    retriever = RAGKnowledgeRetriever(top_k=2)
    retriever.add_documents([
        "RAG 通过检索外部知识库降低大模型幻觉。",
        "向量数据库用于存储和召回文档嵌入。",
        "Agent 可以调用工具完成多步推理任务。",
    ])
    result = retriever.answer("RAG 如何降低幻觉？")
    print("sources:", result["sources"])
    print("answer:", result["answer"])
