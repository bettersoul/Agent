"""
Agent 的反射/自我批评（Reflection）机制
Auto-generated module skeleton.
"""

"""Agent 反射/自我批评机制（Reflection）。日期标记 2026-12-09。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional

# 占位 LLM 接口：输入 prompt 字符串，返回文本响应
LLMCall = Callable[[str], str]


def _default_llm(prompt: str) -> str:
    """占位 LLM，返回固定的自评文本，便于离线演示。"""
    return "批评：答案缺少边界情况；建议：补充失败路径与验证步骤。"


@dataclass
class ReflectionResult:
    """单轮反射的结果。"""

    attempt: str
    critique: str
    revised: str
    score: int  # 0-10，自评分


@dataclass
class Reflector:
    """自我批评/反射器：对 Agent 输出做评审并迭代改进。

    流程：评审输出 -> 生成修改稿 -> 自评分；达到阈值或轮数上限即停止。
    """

    llm: LLMCall = _default_llm
    max_rounds: int = 2
    threshold: int = 7
    history: List[ReflectionResult] = field(default_factory=list)

    def _critique(self, attempt: str) -> str:
        """调用 LLM 对当前输出给出批评意见。"""
        return self.llm(f"请严格批评以下输出并指出问题：{attempt}")

    def _revise(self, attempt: str, critique: str) -> str:
        """根据批评意见生成修改稿。"""
        return self.llm(f"原输出：{attempt}\n批评：{critique}\n请给出改进版。")

    def _score(self, revised: str) -> int:
        """对修改稿做简单自评分（占位规则）。"""
        base = 6
        bonus = min(2, revised.count("建议"))
        penalty = 1 if "失败路径" not in revised and len(revised) > 10 else 0
        return max(0, min(10, base + bonus - penalty))

    def refine(self, task_output: str) -> ReflectionResult:
        """对任务输出执行反射循环，返回最佳结果。"""
        current = task_output
        best: Optional[ReflectionResult] = None
        for _ in range(self.max_rounds):
            critique = self._critique(current)
            revised = self._revise(current, critique)
            result = ReflectionResult(current, critique, revised, self._score(revised))
            self.history.append(result)
            if best is None or result.score > best.score:
                best = result
            if result.score >= self.threshold:
                break
            current = revised
        assert best is not None
        return best


if __name__ == "__main__":
    reflector = Reflector()
    final = reflector.refine("答案：直接返回结果。")
    print("尝试数:", len(reflector.history))
    print("最佳评分:", final.score)
    print("终稿:", final.revised)
