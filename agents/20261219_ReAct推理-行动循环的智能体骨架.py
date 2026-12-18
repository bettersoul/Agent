"""
ReAct 推理-行动循环的智能体骨架
Auto-generated module skeleton.
"""

"""ReAct 推理-行动循环智能体骨架 (2026-12-19)。"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple


@dataclass
class Step:
    """单步记录：思考、行动与观测。"""
    thought: str
    action: Optional[str] = None
    action_input: Optional[str] = None
    observation: Optional[str] = None


class ReActAgent:
    """ReAct 智能体：交替进行推理(Thought/Action)与外部工具观测(Observation)的循环骨架。

    推理接口通过外部注入的 `llm` 占位函数完成，返回形如
    `{"thought": str, "action": Optional[str], "action_input": Optional[str]}`
    的字典；`action` 为 None 时视为给出最终答案并结束循环。
    """

    def __init__(
        self,
        llm: Callable[[List[Step]], Dict[str, Optional[str]]],
        tools: Dict[str, Callable[[str], str]],
        max_steps: int = 5,
    ) -> None:
        self.llm = llm
        self.tools = tools
        self.max_steps = max_steps

    def run(self, query: str) -> Tuple[str, List[Step]]:
        """执行 ReAct 循环，返回 (最终答案, 步骤轨迹)。"""
        history: List[Step] = []
        answer = ""
        for i in range(self.max_steps):
            decision = self.llm(history)
            thought = decision.get("thought") or ""
            action = decision.get("action")
            action_input = decision.get("action_input")
            step = Step(thought=thought, action=action, action_input=action_input)
            history.append(step)

            if action is None:
                answer = action_input or thought
                break

            if action not in self.tools:
                step.observation = f"未知工具: {action}"
                continue
            try:
                step.observation = self.tools[action](action_input or "")
            except Exception as exc:  # 工具异常转为观测，保持循环可继续
                step.observation = f"工具执行失败: {exc}"
        else:
            answer = f"达到最大步数 {self.max_steps}，未能得出结论。"
        return answer, history


def _demo_llm(history: List[Step]) -> Dict[str, Optional[str]]:
    """演示用占位 LLM：首轮调用计算器，次轮给出最终答案。"""
    if not history:
        return {"thought": "需要先计算 6*7", "action": "calc", "action_input": "6*7"}
    last = history[-1].observation or ""
    return {"thought": f"拿到结果 {last}", "action": None, "action_input": f"答案是 {last}"}


if __name__ == "__main__":
    tools = {"calc": lambda expr: str(eval(expr, {"__builtins__": {}}))}
    agent = ReActAgent(llm=_demo_llm, tools=tools, max_steps=4)
    final, trace = agent.run("6*7 等于多少？")
    for i, s in enumerate(trace, 1):
        print(f"[{i}] thought={s.thought!r} action={s.action!r} input={s.action_input!r} obs={s.observation!r}")
    print("FINAL:", final)
