"""
Agent 的反射/自我批评（Reflection）机制
Auto-generated module skeleton.
"""

"""Agent 反射/自我批评（Reflection）机制模块。日期：2026-12-28"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional


@dataclass
class Reflection:
    """一次自我批评记录。"""
    attempt: int
    draft: str
    critique: str
    score: float


class ReflectiveAgent:
    """带反射机制的 Agent：生成草稿 -> 自我批评 -> 依据反馈修订。

    generate 与 critique 均通过构造注入，便于替换为真实 LLM 调用。
    """

    def __init__(
        self,
        generate: Callable[[str, Optional[str]], str],
        critique: Callable[[str, str], tuple[str, float]],
        max_rounds: int = 3,
        score_threshold: float = 0.8,
    ) -> None:
        self._generate = generate
        self._critique = critique
        self._max_rounds = max_rounds
        self._score_threshold = score_threshold
        self.history: List[Reflection] = []

    def run(self, task: str) -> str:
        """执行任务，返回达到阈值或轮数耗尽时的最佳草稿。"""
        draft = self._generate(task, None)
        best_draft, best_score = draft, -1.0
        for i in range(1, self._max_rounds + 1):
            critique, score = self._critique(task, draft)
            self.history.append(Reflection(i, draft, critique, score))
            if score > best_score:
                best_draft, best_score = draft, score
            if score >= self._score_threshold:
                return draft
            draft = self._generate(task, critique)
        return best_draft

    def summary(self) -> str:
        """输出反射历史摘要。"""
        return "\n".join(
            f"轮次{r.attempt}: score={r.score:.2f} | {r.critique}" for r in self.history
        )


def _demo_generate(task: str, feedback: Optional[str]) -> str:
    """占位生成函数：模拟 LLM 生成。"""
    return f"[草稿] {task}" if feedback is None else f"[修订] {task} (依据: {feedback})"


def _demo_critique(task: str, draft: str) -> tuple[str, float]:
    """占位批评函数：模拟 LLM 自我评审。"""
    score = min(1.0, 0.5 + 0.1 * draft.count("修订"))
    return (f"长度{len(draft)}，建议精简" if score < 0.8 else "合格"), score


if __name__ == "__main__":
    agent = ReflectiveAgent(_demo_generate, _demo_critique, max_rounds=3)
    print("最终结果:", agent.run("写一段产品介绍"))
    print("--- 反射历史 ---")
    print(agent.summary())
