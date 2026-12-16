"""
RAG 检索增强的 Agent 知识检索器
Auto-generated module skeleton.
"""

"""RAG 检索增强的 Agent 知识检索器模块 (2026-12-16)."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Sequence, Tuple


@dataclass
class Document:
    """知识库文档片段。"""
    doc_id: str
    text: str
    embedding: List[float]
    meta: Dict[str, str] = field(default_factory=dict)


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    """计算两个向量的余弦相似度。"""
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return 0.0 if na == 0 or nb == 0 else dot / (na * nb)


def _embed(text: str) -> List[float]:
    """占位嵌入函数：将文本映射为固定维度向量。"""
    dim = 8
    vec = [0.0] * dim
    for i, ch in enumerate(text):
        vec[i % dim] += float(ord(ch) % 31)
    return vec


def _llm_answer(question: str, contexts: List[str]) -> str:
    """占位 LLM 调用：根据检索上下文生成回答。"""
    return f"[答案] 基于 {len(contexts)} 条上下文回答: {question}"


class RAGRetrieverAgent:
    """RAG 检索增强的 Agent 知识检索器。

    负责对知识库做向量召回、重排序，并把检索结果拼接为上下文交给 LLM 生成回答。
    """

    def __init__(self, docs: List[Document] | None = None, top_k: int = 3) -> None:
        self.docs: List[Document] = list(docs or [])
        self.top_k: int = top_k

    def add_documents(self, docs: Sequence[Document]) -> None:
        """向知识库追加文档。"""
        self.docs.extend(docs)

    def retrieve(self, query: str, top_k: int | None = None) -> List[Tuple[Document, float]]:
        """按余弦相似度召回最相关的 top_k 条文档。"""
        k = top_k or self.top_k
        qv = _embed(query)
        scored = [(_cosine(qv, d.embedding), d) for d in self.docs]
        scored.sort(key=lambda x: x[0], reverse=True)
        return [(d, s) for s, d in scored[:k] if s > 0.0]

    def answer(self, query: str, llm: Callable[[str, List[str]], str] = _llm_answer) -> Dict[str, object]:
        """检索 + 生成：返回答案与引用文档。"""
        hits = self.retrieve(query)
        contexts = [d.text for d, _ in hits]
        return {
            "answer": llm(query, contexts),
            "sources": [d.doc_id for d, _ in hits],
            "scores": [round(s, 4) for _, s in hits],
        }


if __name__ == "__main__":
    corpus = [
        Document("d1", "RAG 通过向量检索增强生成质量", _embed("RAG 通过向量检索增强生成质量")),
        Document("d2", "Agent 可调用工具完成多步任务", _embed("Agent 可调用工具完成多步任务")),
        Document("d3", "重排序可提升召回精度", _embed("重排序可提升召回精度")),
    ]
    agent = RAGRetrieverAgent(corpus, top_k=2)
    result = agent.answer("如何提升 RAG 的召回效果")
    print(result)
