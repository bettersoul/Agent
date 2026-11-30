"""
带工具调用（function calling）的 Agent Tool 抽象
Auto-generated module skeleton.
"""

"""带工具调用（function calling）的 Agent Tool 抽象。日期标记 2026-11-30。"""
from __future__ import annotations

import inspect
import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

# 假设存在的通用 LLM 接口占位：入参为消息列表与工具 schema，返回带 tool_calls 的响应。
def call_llm(messages: List[Dict[str, Any]], tools: List[Dict[str, Any]]) -> Dict[str, Any]:
    raise NotImplementedError("LLM 接口占位")


@dataclass
class Tool:
    """单个可被 Agent 调用的工具，封装名称、描述、参数 schema 与实现。"""

    name: str
    description: str
    handler: Callable[..., Any]
    parameters: Dict[str, Any] = field(default_factory=dict)

    def schema(self) -> Dict[str, Any]:
        """输出 OpenAI function calling 风格的 JSON Schema。"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters or self._infer_parameters(),
            },
        }

    def _infer_parameters(self) -> Dict[str, Any]:
        """根据 handler 签名推断基础参数 schema（全部视为 string）。"""
        props = {
            name: {"type": "string"}
            for name in inspect.signature(self.handler).parameters
        }
        return {"type": "object", "properties": props, "required": list(props)}

    def invoke(self, arguments: Dict[str, Any]) -> str:
        """执行工具并将结果序列化为字符串，异常转为错误信息。"""
        try:
            return json.dumps(self.handler(**arguments), ensure_ascii=False)
        except Exception as exc:  # 工具异常不应中断 Agent 循环
            return json.dumps({"error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False)


class ToolRegistry:
    """工具注册表，负责注册、查询与批量导出 schema。"""

    def __init__(self) -> None:
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"工具重复注册: {tool.name}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Optional[Tool]:
        return self._tools.get(name)

    def schemas(self) -> List[Dict[str, Any]]:
        return [t.schema() for t in self._tools.values()]


class Agent:
    """最小可用 Agent：循环调用 LLM，分发工具调用，直至无 tool_calls。"""

    def __init__(self, registry: ToolRegistry, system: str = "", max_steps: int = 4) -> None:
        self.registry = registry
        self.system = system
        self.max_steps = max_steps

    def run(self, user_input: str) -> str:
        messages: List[Dict[str, Any]] = [{"role": "user", "content": user_input}]
        if self.system:
            messages.insert(0, {"role": "system", "content": self.system})
        for _ in range(self.max_steps):
            resp = call_llm(messages, self.registry.schemas())
            messages.append(resp)
            tool_calls = resp.get("tool_calls") or []
            if not tool_calls:
                return resp.get("content", "")
            for call in tool_calls:
                fn = call.get("function", {})
                tool = self.registry.get(fn.get("name", ""))
                args = json.loads(fn.get("arguments") or "{}")
                result = tool.invoke(args) if tool else '{"error": "unknown tool"}'
                messages.append({
                    "role": "tool",
                    "tool_call_id": call.get("id"),
                    "content": result,
                })
        return "达到最大步数仍未完成"


if __name__ == '__main__':
    registry = ToolRegistry()
    registry.register(Tool("add", "两数相加", lambda a, b: float(a) + float(b)))
    registry.register(Tool(
        "upper", "转大写",
        lambda text: text.upper(),
        {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]},
    ))
    print(json.dumps(registry.schemas(), ensure_ascii=False, indent=2))
    print(registry.get("add").invoke({"a": "1", "b": "2"}))
    print(registry.get("upper").invoke({"text": "agent"}))
