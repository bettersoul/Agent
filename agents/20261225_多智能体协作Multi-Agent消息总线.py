"""
多智能体协作（Multi-Agent）消息总线
Auto-generated module skeleton.
"""

"""多智能体协作消息总线模块。日期: 2026-12-25"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Any
import collections


@dataclass
class Message:
    """总线中传递的一条消息。"""
    sender: str
    topic: str
    payload: Any
    meta: Dict[str, Any] = field(default_factory=dict)


class MessageBus:
    """多智能体消息总线：支持发布/订阅、点对点投递与广播历史回放。

    用法:
        bus = MessageBus()
        bus.subscribe("agent_a", "task.done", handler)
        bus.publish("agent_b", "task.done", {"id": 1})
    """

    def __init__(self, history_size: int = 100) -> None:
        self._subs: Dict[str, List[Tuple[str, Callable[[Message], None]]]] = collections.defaultdict(list)
        self._inbox: Dict[str, collections.deque[Message]] = collections.defaultdict(collections.deque)
        self._history: collections.deque[Message] = collections.deque(maxlen=history_size)
        self._seq: int = 0

    def subscribe(self, agent: str, topic: str, handler: Callable[[Message], None]) -> None:
        """订阅指定主题，收到消息时回调 handler。"""
        self._subs[topic].append((agent, handler))

    def publish(self, sender: str, topic: str, payload: Any, **meta: Any) -> Message:
        """发布消息，投递给所有订阅者并存档。"""
        self._seq += 1
        msg = Message(sender, topic, payload, {"seq": self._seq, **meta})
        self._history.append(msg)
        for agent, handler in self._subs.get(topic, []):
            handler(msg)
            self._inbox[agent].append(msg)
        return msg

    def send(self, sender: str, recipient: str, payload: Any) -> Message:
        """点对点发送，直接进入收件箱。"""
        self._seq += 1
        msg = Message(sender, f"dm.{recipient}", payload, {"seq": self._seq})
        self._inbox[recipient].append(msg)
        return msg

    def receive(self, agent: str) -> List[Message]:
        """取出并清空该智能体收件箱中的消息。"""
        msgs = list(self._inbox.get(agent, ()))
        self._inbox[agent].clear()
        return msgs

    def replay(self, topic: str) -> List[Message]:
        """回放历史中指定主题的消息。"""
        return [m for m in self._history if m.topic == topic]


if __name__ == "__main__":
    bus = MessageBus()
    log: List[str] = []
    bus.subscribe("planner", "task.done", lambda m: log.append(f"planner<-{m.sender}:{m.payload}"))
    bus.subscribe("reviewer", "task.done", lambda m: log.append(f"reviewer<-{m.sender}:{m.payload}"))
    bus.publish("coder", "task.done", {"id": 7})
    bus.send("coder", "planner", "请复核")
    print("\n".join(log))
    print("planner inbox:", [m.payload for m in bus.receive("planner")])
    print("replay:", len(bus.replay("task.done")))
