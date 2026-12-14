"""
多智能体协作（Multi-Agent）消息总线
Auto-generated module skeleton.
"""

"""多智能体协作消息总线模块。

提供基于主题订阅/发布的轻量级消息总线，支持同步投递与协同登记。
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

Handler = Callable[["Message"], None]
Proposal = Callable[[str, str], Optional[str]]


@dataclass
class Message:
    """总线中的一条消息。

    Attributes:
        sender: 发送方智能体名称。
        topic: 消息主题，用于路由。
        payload: 消息负载。
        correlation_id: 协同链路标识，用于关联多轮协作。
    """

    sender: str
    topic: str
    payload: str
    correlation_id: Optional[str] = None


class MessageBus:
    """多智能体消息总线。

    支持按主题订阅处理器、发布消息以及登记协作提案处理器。
    """

    def __init__(self) -> None:
        self._subscribers: Dict[str, List[Handler]] = defaultdict(list)
        self._proposals: Dict[str, Proposal] = {}
        self._history: List[Message] = []

    def subscribe(self, topic: str, handler: Handler) -> None:
        """为指定主题订阅一个处理器。"""
        self._subscribers[topic].append(handler)

    def register_proposal(self, name: str, proposal: Proposal) -> None:
        """登记一个协作提案处理器。"""
        self._proposals[name] = proposal

    def publish(self, message: Message) -> int:
        """发布消息并同步投递给所有订阅者，返回投递次数。"""
        self._history.append(message)
        handlers = self._subscribers.get(message.topic, [])
        for handler in handlers:
            handler(message)
        return len(handlers)

    def propose(self, name: str, sender: str, topic: str) -> Optional[str]:
        """调用协作提案处理器，返回处理结果。"""
        proposal = self._proposals.get(name)
        return proposal(sender, topic) if proposal else None

    @property
    def history(self) -> List[Message]:
        """返回已发布消息的历史快照。"""
        return list(self._history)


if __name__ == "__main__":
    bus = MessageBus()
    received: List[str] = []

    bus.subscribe("plan", lambda m: received.append(f"planner<-{m.sender}:{m.payload}"))
    bus.subscribe("plan", lambda m: received.append(f"reviewer<-{m.sender}:{m.payload}"))
    bus.register_proposal(
        "assign",
        lambda sender, topic: f"{sender} 提议在 {topic} 上协作",
    )

    delivered = bus.publish(Message(sender="orchestrator", topic="plan", payload="开始任务", correlation_id="c-1"))
    print("投递次数:", delivered)
    print("接收记录:", received)
    print("提案结果:", bus.propose("assign", "planner", "plan"))
    print("历史消息数:", len(bus.history))
