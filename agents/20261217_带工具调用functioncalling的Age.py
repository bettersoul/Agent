"""
带工具调用（function calling）的 Agent Tool 抽象
Auto-generated module skeleton.
"""

"""带工具调用（function calling）的 Agent Tool 抽象 —— 2026-12-17"""
from __future__ import annotations
import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class Tool:
    """单个可被 Agent 调用的工具。封装名称、描述、参数 schema 与实现函数。"""
    name: str
    description: str
    parameters: Dict[str, Any]
    func: Callable[..., Any]

    def to_schema(self) -> Dict[str, Any]:
        """导出 OpenAI function calling 风格的工具描述。"""
        return {"type": "function", "function": {
            "name": self.name, "description": self.description, "parameters": self.parameters}}

    def run(self, args: Dict[str, Any]) -> Any:
        """按入参字典调用实现函数。"""
        return self.func(**args)


@dataclass
class ToolRegistry:
    """工具注册表：维护 name -> Tool 映射，并向 LLM 暴露 schema 列表。"""
    _tools: Dict[str, Tool] = field(default_factory=dict)

    def register(self, tool: Tool) -> "ToolRegistry":
        if tool.name in self._tools:
            raise ValueError(f"duplicate tool: {tool.name}")
        self._tools[tool.name] = tool
        return self

    def schemas(self) -> List[Dict[str, Any]]:
        return [t.to_schema() for t in self._tools.values()]

    def dispatch(self, name: str, arguments: str | Dict[str, Any]) -> str:
        """按 function calling 结果分发调用，返回统一字符串结果。"""
        if name not in self._tools:
            return json.dumps({"error": f"unknown tool: {name}"}, ensure_ascii=False)
        args = json.loads(arguments) if isinstance(arguments, str) else arguments
        try:
            return json.dumps({"ok": True, "result": self._tools[name].run(args)}, ensure_ascii=False)
        except Exception as exc:  # noqa: BLE001
            return json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False)


def llm_call(messages: List[Dict[str, Any]], tools: List[Dict[str, Any]]) -> Dict[str, Any]:
    """占位 LLM 接口：真实实现应返回含 tool_calls 的消息。"""
    return {"role": "assistant", "content": None, "tool_calls": [
        {"id": "call_1", "type": "function",
         "function": {"name": "add", "arguments": '{"a": 3, "b": 4}'}}]}


class ToolAgent:
    """最小 Agent：把工具 schema 交给 LLM，并执行其返回的工具调用。"""

    def __init__(self, registry: ToolRegistry, model: str = "gpt-4o-mini") -> None:
        self.registry = registry
        self.model = model
        self.messages: List[Dict[str, Any]] = [{"role": "system", "content": "You can call tools."}]

    def ask(self, user_input: str) -> str:
        self.messages.append({"role": "user", "content": user_input})
        msg = llm_call(self.messages, self.registry.schemas())
        self.messages.append(msg)
        results: List[str] = []
        for call in msg.get("tool_calls") or []:
            fn = call["function"]
            out = self.registry.dispatch(fn["name"], fn.get("arguments", "{}"))
            self.messages.append({"role": "tool", "tool_call_id": call["id"], "content": out})
            results.append(out)
        return "; ".join(results) or (msg.get("content") or "")


if __name__ == "__main__":
    reg = ToolRegistry()
    reg.register(Tool(
        name="add", description="两数相加",
        parameters={"type": "object", "properties": {
            "a": {"type": "number"}, "b": {"type": "number"}}, "required": ["a", "b"]},
        func=lambda a, b: a + b))
    print("schemas:", json.dumps(reg.schemas(), ensure_ascii=False))
    print("result:", ToolAgent(reg).ask("3 加 4 等于多少"))
