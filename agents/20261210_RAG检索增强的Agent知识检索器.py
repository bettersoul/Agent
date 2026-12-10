"""
RAG 检索增强的 Agent 知识检索器
Auto-generated module skeleton.
"""

"""RAG 检索增强的 Agent 知识检索器 (2026-12-10)。"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple


def embed(text: str) -> List[float]:
    """占位嵌入函数：真实环境替换为 LLM/Embedding 接口。"""
    vec = [0.0] * 8
    for i, ch in enumerate(text.lower()):
        vec[ord(ch) % 8] += 1.0 + (i % 3) * 0.1
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    """余弦相似度。"""
    return sum(x * y for x, y in zip(a, b))


@dataclass
class Document:
    """知识片段。"""
    doc_id: str
    content: str
    metadata: Dict[str, str] = field(default_factory=dict)


class RAGRetriever:
    """RAG 检索增强的知识检索器，支持索引、检索与拼接上下文。

    用法::

        r = RAGRetriever()
        r.add_documents([Document("1", "Python 是一种编程语言")])
        result = r.retrieve("编程语言", top_k=1)
        context = r.build_context("编程语言")
    """

    def __init__(self, min_score: float = 0.05) -> None:
        self._docs: Dict[str, Document] = {}
        self._vectors: Dict[str, List[float]] = {}
        self.min_score = min_score

    def add_documents(self, docs: Sequence[Document]) -> None:
        """批量建立索引。"""
        for doc in docs:
            self._docs[doc.doc_id] = doc
            self._vectors[doc.doc_id] = embed(doc.content)

    def retrieve(self, query: str, top_k: int = 3) -> List[Tuple[Document, float]]:
        """按相似度返回 top_k 片段，低于阈值丢弃。"""
        if not self._docs:
            return []
        q_vec = embed(query)
        scored = [
            (self._docs[did], cosine(q_vec, vec))
            for did, vec in self._vectors.items()
        ]
        scored = [pair for pair in scored if pair[1] >= self.min_score]
        scored.sort(key=lambda pair: pair[1], reverse=True)
        return scored[:top_k]

    def build_context(self, query: str, top_k: int = 3) -> str:
        """拼接检索结果作为 Agent 提示上下文。"""
        hits: List[Tuple[Document, float]] = self.retrieve(query, top_k)
        if not hits:
            return ""
        parts: List[str] = []
        for idx, (doc, score) in enumerate(hits, 1):
            parts.append(f"[{idx}] ({score:.2f}) {doc.content}")
        return "\n".join(parts)

    def answer(self, query: str, top_k: int = 3) -> str:
        """占位 Agent 回答：真实环境将 context 交给 LLM。"""
        ctx: str = self.build_context(query, top_k)
        return f"基于知识: {ctx}" if ctx else "未检索到相关知识。"


if __name__ == "__main__":
    retriever = RAGRetriever()
    retriever.add_documents([
        Document("d1", "Python 是一种解释型编程语言，语法简洁。"),
        Document("d2", "RAG 通过检索外部知识增强大模型回答。"),
        Document("d3", "向量数据库常用于存储嵌入向量。"),
    ])
    for q in ["编程语言", "检索增强", "天气"]:
        print(f"Q: {q}\nA: {retriever.answer(q)}\n")
