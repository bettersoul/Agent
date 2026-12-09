"""
Agent 的反射/自我批评（Reflection）机制
Auto-generated module skeleton.
"""

"""Agent 反射/自我批评机制模块。

日期: 2026-12-09
提供 ReflectionAgent：在给出最终回答前，生成草稿、自我批评、迭代改进。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional


def _llm(prompt: str) -> str:
    """占位 LLM 接口：实际使用时应替换为真实模型调用。"""
    return f"[draft answer for] {prompt}"


@dataclass
class Critique:
    """一次自我批评的结果。"""

    iteration: int
    issues: List[str] = field(default_factory=list)
    score: float = 0.0  # 0~1，越高越好

    @property
    def passed(self) -> bool:
        """达到阈值即认为草稿可接受。"""
        return self.score >= 0.8 and not self.issues


class ReflectionAgent:
    """带自我批评（Reflection）循环的 Agent。

    流程：生成草稿 -> 自我批评 -> 若未通过则依据批评改进 -> 重复，
    直到通过或达到最大迭代次数。
    """

    def __init__(
        self,
        llm: Callable[[str], str] = _llm,
        critic: Optional[Callable[[str], Critique]] = None,
        max_rounds: int = 3,
    ) -> None:
        self.llm = llm
        self.critic = critic or self._default_critic
        self.max_rounds = max_rounds
        self.history: List[Critique] = []

    def _default_critic(self, draft: str) -> Critique:
        """默认批评器：按草稿长度粗略打分，便于演示。"""
        score = min(1.0, len(draft) / 120)
        issues = [] if score >= 0.8 else ["内容过于简短", "缺少细节支撑"]
        return Critique(iteration=0, issues=issues, score=score)

    def run(self, task: str) -> str:
        """执行带反射的回答生成，返回最终答案。"""
        draft = self.llm(f"请回答任务：{task}")
        for i in range(1, self.max_rounds + 1):
            critique = self.critic(draft)
            critique.iteration = i
            self.history.append(critique)
            if critique.passed:
                break
            feedback = "；".join(critique.issues)
            draft = self.llm(f"原草稿：{draft}\n批评：{feedback}\n请改进后重新作答。")
        return draft

    def summary(self) -> str:
        """返回反思过程的简要总结。"""
        return "\n".join(
            f"第{c.iteration}轮 分数={c.score:.2f} 问题={c.issues or '无'}"
            for c in self.history
        )


if __name__ == "__main__":
    agent = ReflectionAgent(max_rounds=3)
    answer = agent.run("解释什么是 Agent 的反射机制")
    print("最终答案:", answer)
    print("反思记录:\n", agent.summary())
