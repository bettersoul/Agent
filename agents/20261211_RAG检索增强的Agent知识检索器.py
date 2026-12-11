"""
RAG 检索增强的 Agent 知识检索器
Auto-generated module skeleton.
"""

"""RAG 检索增强的 Agent 知识检索器（2026-12-11）。仅依赖标准库。"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Sequence, Tuple

LLM = Callable[[str], str]  # 占位 LLM 接口：提示词 -> 文本


def _tokenize(text: str) -> List[str]:
    """中英文混排的极简分词：英文按词、中文按字。"""
    return re.findall(r"[a-zA-Z0-9]+|[\u4e00-\u9fff]", text.lower())


def _bm25_scores(query: str, docs: Sequence[str], k1: float = 1.5, b: float = 0.75) -> List[float]:
    """对文档集合计算 BM25 相关性分数。"""
    q_terms = _tokenize(query)
    tokenized = [_tokenize(d) for d in docs]
    avg_len = sum(len(t) for t in tokenized) / max(len(docs), 1)
    df: Dict[str, int] = {}
    for toks in tokenized:
        for term in set(toks):
            df[term] = df.get(term, 0) + 1
    n = len(docs)
    scores: List[float] = []
    for toks in tokenized:
        tf: Dict[str, int] = {}
        for term in toks:
            tf[term] = tf.get(term, 0) + 1
        score = 0.0
        for term in q_terms:
            if term not in tf:
                continue
            idf = math.log(1 + (n - df.get(term, 0) + 0.5) / (df.get(term, 0) + 0.5))
            freq = tf[term]
            score += idf * freq * (k1 + 1) / (freq + k1 * (1 - b + b * len(toks) / max(avg_len, 1e-9)))
        scores.append(score)
    return scores


@dataclass
class KnowledgeRetriever:
    """RAG 知识检索器：BM25 召回 + LLM 重排 + 带引用答案生成。

    Attributes:
        documents: 原始知识片段列表。
        llm: 可选的 LLM 占位函数，用于重排与生成；为 None 时走规则路径。
        top_k: 最终返回的片段数量。
    """

    documents: List[str] = field(default_factory=list)
    llm: LLM | None = None
    top_k: int = 3

    def add(self, text: str) -> None:
        """向知识库追加一个片段。"""
        self.documents.append(text)

    def _rerank(self, query: str, candidates: List[Tuple[int, float]]) -> List[Tuple[int, float]]:
        """若提供了 LLM，则让其对候选片段重排；否则保持 BM25 顺序。"""
        if self.llm is None or len(candidates) <= 1:
            return candidates
        listing = "\n".join(f"[{i}] {self.documents[idx][:120]}" for i, (idx, _) in enumerate(candidates))
        prompt = f"问题：{query}\n候选片段：\n{listing}\n按相关性输出序号，逗号分隔："
        raw = self.llm(prompt)
        order = [int(x) for x in re.findall(r"\d+", raw)]
        if sorted(order) != list(range(len(candidates))):
            return candidates
        return [candidates[i] for i in order]

    def retrieve(self, query: str, top_k: int | None = None) -> List[Tuple[str, float]]:
        """检索与问题最相关的文档片段，返回 (文本, 分数) 列表。"""
        if not self.documents:
            return []
        k = top_k or self.top_k
        scores = _bm25_scores(query, self.documents)
        ranked = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)[: max(k * 3, k)]
        ranked = self._rerank(query, ranked)[:k]
        return [(self.documents[i], s) for i, s in ranked]

    def answer(self, query: str) -> str:
        """检索并生成带引用的回答；无 LLM 时返回拼接的上下文。"""
        hits = self.retrieve(query)
        if not hits:
            return "知识库为空，无法回答。"
        context = "\n".join(f"[{i + 1}] {text}" for i, (text, _) in enumerate(hits))
        if self.llm is None:
            return f"基于检索结果：\n{context}"
        prompt = f"依据以下资料回答问题，并标注引用编号。\n资料：\n{context}\n问题：{query}\n回答："
        return self.llm(prompt)


if __name__ == "__main__":
    kb = KnowledgeRetriever(
        documents=[
            "RAG 通过外部知识检索增强大模型的回答准确性。",
            "BM25 是一种基于词频与逆文档频率的经典检索算法。",
            "Agent 可以通过工具调用规划多步任务。",
            "向量数据库常用于语义相似度检索。",
        ]
    )
    q = "RAG 如何提升回答准确性？"
    for text, score in kb.retrieve(q, top_k=2):
        print(f"{score:.3f} | {text}")
    print(kb.answer(q))
