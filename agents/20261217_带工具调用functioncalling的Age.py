"""
带工具调用（function calling）的 Agent Tool 抽象
Auto-generated module skeleton.
"""

"""Agent Tool 抽象：支持 function calling 的轻量工具注册与分发模块（2026-12-17）。"""
from __future__ import annotations

import inspect
import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class Tool:
    """单个可被 Agent 调用的工具，携带 JSON Schema 供 LLM 生成调用参数。"""

    name: str
    description: str
    func: Callable[..., Any]
    parameters: Dict[str, Any] = field(default_factory=lambda: {"type": "object", "properties": {}})

    def schema(self) -> Dict[str, Any]:
        """返回 OpenAI function calling 风格的描述。"""
        return {
            "type": "function",
            "function": {"name": self.name, "description": self.description, "parameters": self.parameters},
        }

    def __call__(self, **kwargs: Any) -> Any:
        return self.func(**kwargs)


class ToolRegistry:
    """工具注册表：集中管理 Tool，按 LLM 返回的 function call 分发并捕获错误。"""

    def __init__(self) -> None:
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> "ToolRegistry":
        """注册工具，允许链式调用。"""
        if tool.name in self._tools:
            raise ValueError(f"duplicate tool: {tool.name}")
        self._tools[tool.name] = tool
        return self

    def decorator(self, name: str, description: str, parameters: Optional[Dict[str, Any]] = None) -> Callable:
        """装饰器方式注册：自动从函数签名推导简单参数 schema。"""
        def wrap(fn: Callable[..., Any]) -> Callable[..., Any]:
            params = parameters or {
                "type": "object",
                "properties": {p: {"type": "string"} for p in inspect.signature(fn).parameters},
            }
            self.register(Tool(name, description, fn, params))
            return fn
        return wrap

    def schemas(self) -> List[Dict[str, Any]]:
        """导出全部工具 schema，可直接作为 LLM 的 tools 参数。"""
        return [t.schema() for t in self._tools.values()]

    def dispatch(self, name: str, arguments: str | Dict[str, Any]) -> Dict[str, Any]:
        """执行一次 function call，返回统一结构，异常不向外抛出。"""
        tool = self._tools.get(name)
        if tool is None:
            return {"ok": False, "error": f"unknown tool: {name}"}
        try:
            args = json.loads(arguments) if isinstance(arguments, str) else arguments
            return {"ok": True, "result": tool(**args)}
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}


def fake_llm(messages: List[Dict[str, Any]], tools: List[Dict[str, Any]]) -> Dict[str, Any]:
    """占位 LLM 调用：模拟模型返回一个 function call。"""
    return {"name": "get_weather", "arguments": json.dumps({"city": "Shanghai"})}


if __name__ == "__main__":
    registry = ToolRegistry()

    @registry.decorator("get_weather", "查询指定城市天气")
    def get_weather(city: str) -> str:
        return f"{city}: 晴，18°C"

    registry.register(
        Tool(
            "add",
            "两数相加",
            lambda a, b: a + b,
            {"type": "object", "properties": {"a": {"type": "number"}, "b": {"type": "number"}},
             "required": ["a", "b"]},
        )
    )

    call = fake_llm([], registry.schemas())
    print("schemas:", json.dumps(registry.schemas(), ensure_ascii=False))
    print("dispatch:", registry.dispatch(call["name"], call["arguments"]))
    print("add:", registry.dispatch("add", {"a": 2, "b": 3}))
    print("missing:", registry.dispatch("nope", {}))
