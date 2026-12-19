"""
带记忆的对话式 Agent 会话管理
Auto-generated module skeleton.
"""

"""带记忆的对话式 Agent 会话管理模块。"""
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


def call_llm(messages: List[Dict[str, str]]) -> str:
    """LLM 占位调用，返回模拟回复。"""
    return f"[mock-llm] 收到 {len(messages)} 条消息，最后一条: {messages[-1]['content']}"


@dataclass
class Message:
    """单条对话消息。"""
    role: str
    content: str


@dataclass
class Session:
    """带记忆的会话，维护历史消息并在窗口内裁剪。"""
    session_id: str
    max_history: int = 20
    messages: List[Message] = field(default_factory=list)

    def add(self, role: str, content: str) -> None:
        """追加消息并裁剪超出窗口的早期记录。"""
        self.messages.append(Message(role, content))
        if len(self.messages) > self.max_history:
            self.messages = self.messages[-self.max_history:]

    def as_payload(self) -> List[Dict[str, str]]:
        """转为 LLM 接口需要的消息字典列表。"""
        return [{"role": m.role, "content": m.content} for m in self.messages]

    def clear(self) -> None:
        """清空会话记忆。"""
        self.messages.clear()


class SessionManager:
    """管理多个会话的生命周期与路由。"""

    def __init__(self, llm: Callable[[List[Dict[str, str]]], str] = call_llm,
                 max_history: int = 20) -> None:
        self._llm = llm
        self._max_history = max_history
        self._sessions: Dict[str, Session] = {}

    def get(self, session_id: str) -> Session:
        """获取或创建指定会话。"""
        if session_id not in self._sessions:
            self._sessions[session_id] = Session(session_id, self._max_history)
        return self._sessions[session_id]

    def chat(self, session_id: str, user_input: str) -> str:
        """在指定会话中完成一轮对话并返回回复。"""
        session = self.get(session_id)
        session.add("user", user_input)
        reply = self._llm(session.as_payload())
        session.add("assistant", reply)
        return reply

    def history(self, session_id: str) -> List[Message]:
        """返回会话历史副本。"""
        return list(self.get(session_id).messages)

    def drop(self, session_id: str) -> bool:
        """删除会话，返回是否成功。"""
        return self._sessions.pop(session_id, None) is not None


if __name__ == "__main__":
    mgr = SessionManager(max_history=6)
    print(mgr.chat("s1", "你好，我叫小明"))
    print(mgr.chat("s1", "我刚才说了什么？"))
    print(mgr.chat("s2", "另一个独立会话"))
    print("s1 历史条数:", len(mgr.history("s1")))
    mgr.drop("s2")
    print("会话数:", len(mgr._sessions))
