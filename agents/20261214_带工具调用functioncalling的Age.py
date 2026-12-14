"""
带工具调用（function calling）的 Agent Tool 抽象
Auto-generated module skeleton.
"""

"""带工具调用（function calling）的 Agent Tool 抽象，2026-12-14。"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class ToolResult:
    """一次工具调用的结果。"""
    name: str
    ok: bool
    content: Any = None
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {"name": self.name, "ok": self.ok, "content": self.content, "error": self.error}


class AgentTool:
    """封装一个可被 LLM 通过 function calling 调用的工具。

    schema 描述参数；handler 接收关键字参数并返回任意可序列化结果。
    """

    def __init__(self, name: str, description: str, schema: Dict[str, Any],
                 handler: Callable[..., Any]) -> None:
        self.name, self.description, self.schema, self.handler = name, description, schema, handler

    def spec(self) -> Dict[str, Any]:
        """返回 OpenAI function calling 风格的 tool 定义。"""
        return {"type": "function", "function": {
            "name": self.name, "description": self.description, "parameters": self.schema}}

    def invoke(self, arguments: Dict[str, Any]) -> ToolResult:
        """执行调用并捕获异常，保证 Agent 流程不中断。"""
        try:
            return ToolResult(self.name, True, self.handler(**arguments))
        except Exception as exc:  # noqa: BLE001
            return ToolResult(self.name, False, error=f"{type(exc).__name__}: {exc}")


class ToolRegistry:
    """工具注册表，负责注册、查找与统一分发。"""

    def __init__(self) -> None:
        self._tools: Dict[str, AgentTool] = {}

    def register(self, tool: AgentTool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"duplicate tool: {tool.name}")
        self._tools[tool.name] = tool

    def specs(self) -> List[Dict[str, Any]]:
        return [t.spec() for t in self._tools.values()]

    def dispatch(self, name: str, arguments: Dict[str, Any]) -> ToolResult:
        tool = self._tools.get(name)
        if tool is None:
            return ToolResult(name, False, error="tool not found")
        return tool.invoke(arguments)


def fake_llm_plan(messages: List[Dict[str, Any]]) -> Dict[str, Any]:
    """占位 LLM：返回一次 function calling 计划（真实场景替换为模型调用）。"""
    return {"name": "add", "arguments": {"a": 2, "b": 3}}


def run_agent(registry: ToolRegistry, query: str, max_steps: int = 3) -> List[ToolResult]:
    """极简执行循环：让模型决定工具调用并收集结果。"""
    messages: List[Dict[str, Any]] = [{"role": "user", "content": query}]
    results: List[ToolResult] = []
    for _ in range(max_steps):
        call = fake_llm_plan(messages)
        if not call:
            break
        result = registry.dispatch(call["name"], call["arguments"])
        results.append(result)
        messages.append({"role": "tool", "content": json.dumps(result.to_dict(), ensure_ascii=False)})
    return results


if __name__ == "__main__":
    reg = ToolRegistry()
    reg.register(AgentTool("add", "两数相加",
                           {"type": "object", "properties": {
                               "a": {"type": "number"}, "b": {"type": "number"}},
                            "required": ["a", "b"]}, lambda a, b: a + b))
    reg.register(AgentTool("divide", "两数相除",
                           {"type": "object", "properties": {
                               "a": {"type": "number"}, "b": {"type": "number"}},
                            "required": ["a", "b"]}, lambda a, b: a / b))
    print(json.dumps(reg.specs(), ensure_ascii=False, indent=2))
    for r in run_agent(reg, "算一下 2 加 3"):
        print(r.to_dict())
    print(reg.dispatch("divide", {"a": 1, "b": 0}).to_dict())
    print(reg.dispatch("missing", {}).to_dict())
