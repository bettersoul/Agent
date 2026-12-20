"""
带工具调用（function calling）的 Agent Tool 抽象
Auto-generated module skeleton.
"""

"""Agent Tool 抽象：支持 function calling 的工具注册与调度。2026-12-21"""
from __future__ import annotations

import json
import inspect
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class Tool:
    """单个可调用工具的元数据封装，用于向 LLM 暴露 function schema。"""
    name: str
    description: str
    func: Callable[..., Any]
    parameters: Dict[str, Any] = field(default_factory=dict)

    def schema(self) -> Dict[str, Any]:
        """返回符合 OpenAI function calling 格式的描述字典。"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters or {
                    "type": "object",
                    "properties": {},
                    "additionalProperties": True,
                },
            },
        }

    def invoke(self, arguments: Dict[str, Any]) -> Any:
        """按给定的参数字典调用底层函数。"""
        return self.func(**arguments)


class ToolRegistry:
    """工具注册表：注册函数、导出 schema、并根据 LLM 的 tool_calls 调度执行。"""

    def __init__(self) -> None:
        self._tools: Dict[str, Tool] = {}

    def register(self, func: Callable[..., Any], name: Optional[str] = None,
                 description: Optional[str] = None) -> Tool:
        """以装饰器方式注册工具；自动从函数签名生成空参数 schema。"""
        tool = Tool(
            name=name or func.__name__,
            description=description or (func.__doc__ or "").strip(),
            func=func,
            parameters={"type": "object", "properties": {}, "required": []},
        )
        self._tools[tool.name] = tool
        return tool

    def tool(self, name: Optional[str] = None, description: Optional[str] = None):
        """装饰器工厂，便于 @registry.tool() 形式注册。"""
        def deco(func: Callable[..., Any]) -> Callable[..., Any]:
            self.register(func, name, description)
            return func
        return deco

    def schemas(self) -> List[Dict[str, Any]]:
        """导出全部工具的 function schema，供 LLM 请求体使用。"""
        return [t.schema() for t in self._tools.values()]

    def dispatch(self, tool_call: Dict[str, Any]) -> Dict[str, Any]:
        """执行单条 tool_call 并返回标准化的结果消息。"""
        fn_name = tool_call.get("function", {}).get("name", "")
        raw_args = tool_call.get("function", {}).get("arguments", "{}")
        args = json.loads(raw_args) if isinstance(raw_args, str) else (raw_args or {})
        tool = self._tools.get(fn_name)
        if tool is None:
            return {"role": "tool", "tool_call_id": tool_call.get("id"),
                    "content": json.dumps({"error": f"unknown tool: {fn_name}"})}
        try:
            result = tool.invoke(args)
        except Exception as exc:  # noqa: BLE001
            return {"role": "tool", "tool_call_id": tool_call.get("id"),
                    "content": json.dumps({"error": f"{type(exc).__name__}: {exc}"})}
        return {"role": "tool", "tool_call_id": tool_call.get("id"),
                "content": json.dumps(result, ensure_ascii=False, default=str)}


def call_llm(messages: List[Dict[str, Any]], tools: List[Dict[str, Any]]) -> Dict[str, Any]:
    """占位 LLM 调用：真实场景替换为模型 SDK，此处返回模拟的 tool_call。"""
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [{
            "id": "call_1",
            "type": "function",
            "function": {"name": "add", "arguments": json.dumps({"a": 2, "b": 3})},
        }],
    }


def run_agent(registry: ToolRegistry, user_input: str, max_steps: int = 3) -> str:
    """最小 Agent 循环：请求模型 → 执行工具 → 回填结果，直到无 tool_calls。"""
    messages: List[Dict[str, Any]] = [{"role": "user", "content": user_input}]
    for _ in range(max_steps):
        reply = call_llm(messages, registry.schemas())
        messages.append(reply)
        calls = reply.get("tool_calls") or []
        if not calls:
            return reply.get("content") or ""
        for c in calls:
            messages.append(registry.dispatch(c))
    return "max_steps reached"


if __name__ == "__main__":
    registry = ToolRegistry()

    @registry.tool(description="计算两个整数之和")
    def add(a: int, b: int) -> int:
        return a + b

    print("schemas:", json.dumps(registry.schemas(), ensure_ascii=False, indent=2))
    print("result:", run_agent(registry, "2 + 3 等于多少？"))
