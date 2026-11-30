"""
带工具调用（function calling）的 Agent Tool 抽象
Auto-generated module skeleton.
"""

"""带工具调用（function calling）的 Agent Tool 抽象。

日期标记：2026-11-30
"""
from __future__ import annotations

import inspect
import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


def _default_llm(messages: List[Dict[str, Any]], tools: List[Dict[str, Any]]) -> Dict[str, Any]:
    """LLM 调用占位函数，实际项目中替换为真实模型调用。"""
    return {"role": "assistant", "content": "（占位响应）"}


@dataclass
class Tool:
    """描述一个可被 Agent 调用的工具，自动从函数签名生成 JSON Schema。"""

    name: str
    description: str
    func: Callable[..., Any]
    schema: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.schema:
            return
        props: Dict[str, Any] = {}
        required: List[str] = []
        for pname, param in inspect.signature(self.func).parameters.items():
            if pname == "self":
                continue
            ann = param.annotation
            tmap = {int: "integer", float: "number", str: "string", bool: "boolean"}
            props[pname] = {"type": tmap.get(ann, "string")}
            if param.default is inspect.Parameter.empty:
                required.append(pname)
        self.schema = {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {"type": "object", "properties": props, "required": required},
            },
        }

    def invoke(self, arguments: Dict[str, Any]) -> Any:
        """校验并执行工具，返回结果或错误信息。"""
        required = self.schema["function"]["parameters"]["required"]
        missing = [k for k in required if k not in arguments]
        if missing:
            return {"error": f"缺少参数: {missing}"}
        try:
            return {"result": self.func(**arguments)}
        except Exception as exc:  # noqa: BLE001
            return {"error": f"{type(exc).__name__}: {exc}"}


class ToolRegistry:
    """工具注册表，负责注册、导出 schema 以及按名称分发调用。"""

    def __init__(self) -> None:
        self._tools: Dict[str, Tool] = {}

    def register(self, name: str, description: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        """装饰器形式的工具注册。"""

        def deco(fn: Callable[..., Any]) -> Callable[..., Any]:
            self._tools[name] = Tool(name=name, description=description, func=fn)
            return fn

        return deco

    def schemas(self) -> List[Dict[str, Any]]:
        """导出供 LLM 使用的工具定义列表。"""
        return [t.schema for t in self._tools.values()]

    def dispatch(self, name: str, arguments: Dict[str, Any]) -> Any:
        """按名称分发调用，未知工具返回错误。"""
        tool = self._tools.get(name)
        return {"error": f"未知工具: {name}"} if tool is None else tool.invoke(arguments)


class Agent:
    """最简 Agent 循环：向 LLM 请求 → 解析 tool_calls → 执行并回填。"""

    def __init__(self, registry: ToolRegistry, llm: Callable[..., Dict[str, Any]] = _default_llm) -> None:
        self.registry = registry
        self.llm = llm

    def run(self, user_input: str, max_steps: int = 3) -> str:
        """运行对话循环，返回最终文本回复。"""
        messages: List[Dict[str, Any]] = [{"role": "user", "content": user_input}]
        for _ in range(max_steps):
            reply = self.llm(messages, self.registry.schemas())
            messages.append(reply)
            calls = reply.get("tool_calls") or []
            if not calls:
                return str(reply.get("content", ""))
            for call in calls:
                fn = call.get("function", {})
                result = self.registry.dispatch(fn.get("name", ""), json.loads(fn.get("arguments", "{}")))
                messages.append({"role": "tool", "name": fn.get("name"), "content": json.dumps(result)})
        return "达到最大步数，未得到最终答案。"


if __name__ == "__main__":
    registry = ToolRegistry()

    @registry.register("add", "两数相加")
    def add(a: int, b: int) -> int:
        return a + b

    @registry.register("greet", "生成问候语")
    def greet(name: str) -> str:
        return f"Hello, {name}!"

    print("Tools:", json.dumps(registry.schemas(), ensure_ascii=False, indent=2))
    print("add:", registry.dispatch("add", {"a": 2, "b": 3}))
    print("add(missing):", registry.dispatch("add", {"a": 2}))
    print("unknown:", registry.dispatch("nope", {}))
    print("agent:", Agent(registry).run("你好"))
