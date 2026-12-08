"""
带记忆的对话式 Agent 会话管理
Auto-generated module skeleton.
"""

"""带记忆的对话式 Agent 会话管理模块（2026-12-08）。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


def call_llm(messages: List[Dict[str, str]]) -> str:
    """占位 LLM 调用接口：真实实现应替换为具体模型调用。"""
    last = messages[-1]["content"] if messages else ""
    return f"[reply] 收到：{last}"


@dataclass
class Turn:
    """单轮对话记录。"""
    role: str
    content: str


class ConversationAgent:
    """带记忆的对话式 Agent。

    维护多轮会话记忆，支持按窗口截断历史、注入系统提示，
    并通过可替换的 LLM 调用函数生成回复。
    """

    def __init__(
        self,
        system_prompt: str = "你是一个简洁的助手。",
        max_turns: int = 10,
        llm: Callable[[List[Dict[str, str]]], str] = call_llm,
    ) -> None:
        self.system_prompt = system_prompt
        self.max_turns = max_turns
        self.llm = llm
        self.turns: List[Turn] = []
        self.extra: Dict[str, str] = {}

    def _history(self) -> List[Dict[str, str]]:
        """构造发送给 LLM 的消息列表，含系统提示与窗口内历史。"""
        msgs = [{"role": "system", "content": self.system_prompt}]
        for t in self.turns[-self.max_turns:]:
            msgs.append({"role": t.role, "content": t.content})
        return msgs

    def remember(self, key: str, value: str) -> None:
        """写入长期键值记忆。"""
        self.extra[key] = value

    def chat(self, user_input: str) -> str:
        """处理一轮用户输入，返回 Agent 回复并记录记忆。"""
        self.turns.append(Turn("user", user_input))
        if self.extra:
            notes = "; ".join(f"{k}={v}" for k, v in self.extra.items())
            self.turns.append(Turn("system", f"记忆：{notes}"))
        reply = self.llm(self._history())
        self.turns.append(Turn("assistant", reply))
        return reply

    def reset(self, keep_memory: bool = False) -> None:
        """清空会话历史，可选保留长期记忆。"""
        self.turns.clear()
        if not keep_memory:
            self.extra.clear()


if __name__ == "__main__":
    agent = ConversationAgent(max_turns=4)
    agent.remember("user_name", "小明")
    print(agent.chat("你好，我是谁？"))
    print(agent.chat("帮我记住我喜欢咖啡"))
    print("历史轮数:", len(agent.turns))
    agent.reset(keep_memory=True)
    print(agent.chat("清空后还记得我吗？"))
