"""
带工具调用（function calling）的 Agent Tool 抽象
Auto-generated module skeleton.
"""

"""带工具调用（function calling）的 Agent Tool 抽象。日期标记 2026-12-04。"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


def _llm_placeholder(prompt: str, tools: List[Dict[str, Any]]) -> Dict[str, Any]:
    """占位 LLM 调用：返回一个模拟的 function call 决策。"""
    return {"name": tools[0]["name"], "arguments": {"a": 3, "b": 4}} if tools else {}


@dataclass
class Tool:
    """单个工具的抽象，封装名称、描述、参数 schema 与实现函数。"""

    name: str
    description: str
    parameters: Dict[str, Any]
    func: Callable[..., Any]

    def schema(self) -> Dict[str, Any]:
        """转换为 LLM function calling 所需的 schema。"""
        return {"name": self.name, "description": self.description, "parameters": self.parameters}

    def __call__(self, **kwargs: Any) -> Any:
        """执行工具实现。"""
        return self.func(**kwargs)


class ToolRegistry:
    """工具注册表，负责注册、查找、导出 schema 并分发调用。"""

    def __init__(self) -> None:
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> "ToolRegistry":
        """注册工具并支持链式调用。"""
        if tool.name in self._tools:
            raise ValueError(f"工具已存在: {tool.name}")
        self._tools[tool.name] = tool
        return self

    def get(self, name: str) -> Tool:
        """按名称获取工具。"""
        if name not in self._tools:
            raise KeyError(f"未找到工具: {name}")
        return self._tools[name]

    def schemas(self) -> List[Dict[str, Any]]:
        """导出全部工具的 schema。"""
        return [t.schema() for t in self._tools.values()]

    def dispatch(self, name: str, arguments: Dict[str, Any]) -> Any:
        """根据 LLM 返回的名称与参数分发调用工具。"""
        return self.get(name)(**arguments)


class Agent:
    """最小 Agent：将用户问题交给 LLM，解析 function call 并执行工具。"""

    def __init__(self, registry: ToolRegistry) -> None:
        self.registry = registry

    def run(self, prompt: str) -> Dict[str, Any]:
        """运行一轮：LLM 决策 -> 工具调用 -> 返回结果。"""
        decision = _llm_placeholder(prompt, self.registry.schemas())
        name: Optional[str] = decision.get("name")
        if not name:
            return {"prompt": prompt, "answer": "无工具调用"}
        result = self.registry.dispatch(name, decision.get("arguments", {}))
        return {"prompt": prompt, "tool": name, "result": result}


if __name__ == "__main__":
    registry = (
        ToolRegistry()
        .register(Tool("add", "两数相加", {"type": "object", "properties": {
            "a": {"type": "number"}, "b": {"type": "number"}}, "required": ["a", "b"]},
            lambda a, b: a + b))
        .register(Tool("echo", "回显文本", {"type": "object", "properties": {
            "text": {"type": "string"}}, "required": ["text"]},
            lambda text: text))
    )
    print(json.dumps(Agent(registry).run("3 加 4 等于几？"), ensure_ascii=False))
