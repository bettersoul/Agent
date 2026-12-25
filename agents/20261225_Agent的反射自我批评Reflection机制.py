"""
Agent 的反射/自我批评（Reflection）机制
Auto-generated module skeleton.
"""

"""Agent 反射/自我批评机制 (2026-12-25)。仅依赖标准库。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional, Protocol


class LLM(Protocol):
    """通用 LLM 调用接口：接收提示词，返回文本。"""
    def __call__(self, prompt: str) -> str: ...


@dataclass
class Attempt:
    """一次尝试的记录：输出与反思批评。"""
    output: str
    critique: str = ""
    score: float = 0.0


class ReflectiveAgent:
    """带反射/自我批评机制的执行器。

    流程：生成 -> 自我批评 -> 若不足则按批评修订 -> 循环至达阈值或上限。
    """

    def __init__(
        self,
        llm: LLM,
        max_rounds: int = 3,
        threshold: float = 0.8,
        grader: Optional[Callable[[str], float]] = None,
    ) -> None:
        self.llm = llm
        self.max_rounds = max_rounds
        self.threshold = threshold
        self.grader = grader or self._default_grader
        self.history: List[Attempt] = []

    def _prompt_generate(self, task: str) -> str:
        return f"任务：{task}\n请给出答案。"

    def _prompt_reflect(self, task: str, output: str) -> str:
        return f"任务：{task}\n答案：{output}\n请批评指出不足与改进建议。"

    def _prompt_revise(self, task: str, output: str, critique: str) -> str:
        return f"任务：{task}\n原答案：{output}\n批评：{critique}\n请据此修订答案。"

    def _default_grader(self, output: str) -> float:
        """简易打分：非空且长度适中得高分，仅作演示占位。"""
        n = len(output.strip())
        return 0.0 if n == 0 else min(1.0, n / 80.0)

    def run(self, task: str) -> Attempt:
        """执行带反射的迭代，返回最佳尝试记录。"""
        output = self.llm(self._prompt_generate(task))
        for _ in range(self.max_rounds):
            critique = self.llm(self._prompt_reflect(task, output))
            score = self.grader(output)
            attempt = Attempt(output, critique, score)
            self.history.append(attempt)
            if score >= self.threshold:
                return attempt
            output = self.llm(self._prompt_revise(task, output, critique))
        final = Attempt(output, "", self.grader(output))
        self.history.append(final)
        return final


def _demo_llm(prompt: str) -> str:
    """演示用占位 LLM：根据提示阶段返回不同文本。"""
    if "批评" in prompt:
        return "内容偏简略，建议补充具体步骤。"
    if "修订" in prompt:
        return "完整答案：拆解问题、验证假设、给出结论并附示例。" * 2
    return "初步答案。"


if __name__ == "__main__":
    agent = ReflectiveAgent(llm=_demo_llm, max_rounds=3)
    best = agent.run("如何设计一个可靠的反射机制？")
    print("最佳输出:", best.output)
    print("得分:", round(best.score, 3))
    print("尝试轮数:", len(agent.history))
