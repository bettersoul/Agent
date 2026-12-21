"""
带工具调用（function calling）的 Agent Tool 抽象
Auto-generated module skeleton.
"""

"""Agent Tool 抽象：支持 function calling 的工具注册与调度 (2026-12-21)。"""
from __future__ import annotations

import inspect
import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List


@dataclass
class Tool:
    """描述一个可被 Agent 调用的工具。"""

    name: str
    description: str
    func: Callable[..., Any]
    parameters: Dict[str, Any] = field(default_factory=dict)

    def schema(self) -> Dict[str, Any]:
        """返回 OpenAI function calling 风格的 JSON Schema。"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters or {"type": "object", "properties": {}},
            },
        }

    def call(self, **kwargs: Any) -> Any:
        """按参数调用工具，忽略函数不接受的额外 key。"""
        sig = inspect.signature(self.func)
        accepts_var = any(p.kind == p.VAR_KEYWORD for p in sig.parameters.values())
        if accepts_var:
            return self.func(**kwargs)
        valid = {k: v for k, v in kwargs.items() if k in sig.parameters}
        return self.func(**valid)


class ToolRegistry:
    """工具注册表：注册、导出 schema、按名调度。"""

    def __init__(self) -> None:
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> "ToolRegistry":
        """注册工具，支持链式调用。"""
        if tool.name in self._tools:
            raise ValueError(f"tool already registered: {tool.name}")
        self._tools[tool.name] = tool
        return self

    def tool(self, name: str, description: str, parameters: Dict[str, Any] | None = None) -> Callable:
        """装饰器形式注册工具。"""
        def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
            self.register(Tool(name, description, fn, parameters or {}))
            return fn
        return decorator

    def schemas(self) -> List[Dict[str, Any]]:
        """导出所有工具的 schema 列表。"""
        return [t.schema() for t in self._tools.values()]

    def dispatch(self, name: str, arguments: Dict[str, Any] | str) -> str:
        """根据模型返回的名称和参数执行工具，返回 JSON 字符串结果。"""
        if name not in self._tools:
            return json.dumps({"error": f"unknown tool: {name}"}, ensure_ascii=False)
        args = json.loads(arguments) if isinstance(arguments, str) else arguments
        try:
            result = self._tools[name].call(**args)
            return json.dumps({"ok": True, "result": result}, ensure_ascii=False, default=str)
        except Exception as exc:  # noqa: BLE001
            return json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False)


def fake_llm(messages: List[Dict[str, Any]], tools: List[Dict[str, Any]]) -> Dict[str, Any]:
    """占位 LLM：返回一次工具调用请求，真实场景替换为模型 SDK。"""
    return {"name": "add", "arguments": json.dumps({"a": 3, "b": 4})}


if __name__ == "__main__":
    reg = ToolRegistry()

    @reg.tool("add", "两数相加", {"type": "object", "properties": {"a": {"type": "number"}, "b": {"type": "number"}}})
    def add(a: float, b: float) -> float:
        return a + b

    reg.register(Tool("greet", "打招呼", lambda name: f"hello, {name}", {"type": "object", "properties": {"name": {"type": "string"}}}))

    req = fake_llm([{"role": "user", "content": "3+4=?"}], reg.schemas())
    out = reg.dispatch(req["name"], req["arguments"])
    print("schemas:", json.dumps(reg.schemas(), ensure_ascii=False))
    print("dispatch:", out)
