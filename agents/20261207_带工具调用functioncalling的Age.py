"""
带工具调用（function calling）的 Agent Tool 抽象
Auto-generated module skeleton.
"""

"""带工具调用（function calling）的 Agent Tool 抽象。

日期标记：2026-12-07
仅依赖标准库，可直接导入运行。
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


def _mock_llm(messages: List[Dict[str, Any]], tools: List[Dict[str, Any]]) -> Dict[str, Any]:
    """占位 LLM 调用：真实实现应返回带 tool_calls 的响应。"""
    return {"role": "assistant", "content": None,
            "tool_calls": [{"id": "call_1", "function": {"name": "add", "arguments": {"a": 2, "b": 3}}}]}


@dataclass
class Tool:
    """单个可被 LLM 调用的工具。"""

    name: str
    description: str
    parameters: Dict[str, Any]
    func: Callable[..., Any]

    def schema(self) -> Dict[str, Any]:
        """输出 OpenAI function calling 兼容的 schema。"""
        return {"type": "function",
                "function": {"name": self.name, "description": self.description,
                             "parameters": self.parameters}}

    def __call__(self, **kwargs: Any) -> Any:
        return self.func(**kwargs)


class ToolRegistry:
    """工具注册表：注册、导出 schema、按名执行。"""

    def __init__(self) -> None:
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def schemas(self) -> List[Dict[str, Any]]:
        return [t.schema() for t in self._tools.values()]

    def call(self, name: str, arguments: Dict[str, Any]) -> Any:
        if name not in self._tools:
            raise KeyError(f"unknown tool: {name}")
        return self._tools[name](**arguments)


@dataclass
class Agent:
    """最小 function calling 循环 Agent。"""

    llm: Callable[[List[Dict[str, Any]], List[Dict[str, Any]]], Dict[str, Any]]
    registry: ToolRegistry = field(default_factory=ToolRegistry)
    max_steps: int = 5

    def run(self, prompt: str) -> str:
        messages: List[Dict[str, Any]] = [{"role": "user", "content": prompt}]
        for _ in range(self.max_steps):
            resp = self.llm(messages, self.registry.schemas())
            messages.append(resp)
            calls = resp.get("tool_calls") or []
            if not calls:
                return resp.get("content") or ""
            for c in calls:
                fn = c["function"]
                args = fn["arguments"]
                if isinstance(args, str):
                    args = json.loads(args)
                try:
                    result = self.registry.call(fn["name"], args)
                except Exception as exc:  # noqa: BLE001
                    result = {"error": str(exc)}
                messages.append({"role": "tool", "tool_call_id": c.get("id"),
                                 "content": json.dumps(result, ensure_ascii=False)})
        return "达到最大步数仍未完成"


if __name__ == "__main__":
    reg = ToolRegistry()
    reg.register(Tool("add", "两数相加", {"type": "object",
                    "properties": {"a": {"type": "number"}, "b": {"type": "number"}},
                    "required": ["a", "b"]}, lambda a, b: a + b))
    agent = Agent(llm=_mock_llm, registry=reg)
    print("schemas:", json.dumps(reg.schemas(), ensure_ascii=False))
    print("result:", agent.run("2 加 3 等于几？"))
