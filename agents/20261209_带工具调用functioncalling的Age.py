"""
带工具调用（function calling）的 Agent Tool 抽象
Auto-generated module skeleton.
"""

"""带工具调用（function calling）的 Agent Tool 抽象。日期: 2026-12-09"""
from __future__ import annotations

import inspect
import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Union


def _fake_llm(messages: List[Dict[str, Any]], tools: List[Dict[str, Any]]) -> Dict[str, Any]:
    """占位 LLM 调用：真实场景替换为模型 API，这里演示返回一次工具调用。"""
    return {"role": "assistant", "tool_calls": [{"name": "add", "arguments": {"a": 2, "b": 3}}]}


@dataclass
class Tool:
    """单个工具抽象：名称、描述、参数 schema 与可调用实现。"""

    name: str
    description: str
    func: Callable[..., Any]
    parameters: Dict[str, Any] = field(default_factory=lambda: {"type": "object", "properties": {}})

    def schema(self) -> Dict[str, Any]:
        """返回 function calling 所需的工具描述。"""
        return {
            "type": "function",
            "function": {"name": self.name, "description": self.description, "parameters": self.parameters},
        }

    def invoke(self, arguments: Union[str, Dict[str, Any]]) -> Any:
        """解析参数并调用工具，支持 JSON 字符串或字典。"""
        args: Dict[str, Any] = json.loads(arguments) if isinstance(arguments, str) else dict(arguments)
        return self.func(**args)


class ToolRegistry:
    """工具注册表：管理工具并生成 schema 列表。"""

    def __init__(self) -> None:
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        """注册工具，重名则抛出 ValueError。"""
        if tool.name in self._tools:
            raise ValueError(f"tool already registered: {tool.name}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool:
        """按名称取工具。"""
        if name not in self._tools:
            raise KeyError(f"unknown tool: {name}")
        return self._tools[name]

    def schemas(self) -> List[Dict[str, Any]]:
        """返回全部工具的 schema。"""
        return [t.schema() for t in self._tools.values()]


class Agent:
    """最小 Agent：循环调用 LLM，执行工具并把结果回填到消息历史。"""

    def __init__(self, registry: ToolRegistry, llm: Callable[..., Dict[str, Any]], max_steps: int = 5) -> None:
        self.registry = registry
        self.llm = llm
        self.max_steps = max_steps

    def run(self, user_input: str) -> str:
        """执行对话循环，直到 LLM 不再请求工具调用。"""
        messages: List[Dict[str, Any]] = [{"role": "user", "content": user_input}]
        for _ in range(self.max_steps):
            reply = self.llm(messages, self.registry.schemas())
            messages.append(reply)
            calls = reply.get("tool_calls") or []
            if not calls:
                return str(reply.get("content", ""))
            for call in calls:
                try:
                    result = self.registry.get(call["name"]).invoke(call.get("arguments", {}))
                except Exception as exc:  # 工具异常回填，避免中断循环
                    result = f"error: {exc}"
                messages.append({"role": "tool", "name": call["name"], "content": json.dumps(result, ensure_ascii=False)})
        return "max steps reached"


def _add(a: int, b: int) -> int:
    """示例工具：两数相加。"""
    return a + b


if __name__ == '__main__':
    registry = ToolRegistry()
    registry.register(
        Tool(
            name="add",
            description="两数相加",
            func=_add,
            parameters={"type": "object", "properties": {"a": {"type": "integer"}, "b": {"type": "integer"}}, "required": ["a", "b"]},
        )
    )
    agent = Agent(registry, _fake_llm)
    print(json.dumps(registry.schemas(), ensure_ascii=False))
    print("result:", agent.run("计算 2 加 3"))
