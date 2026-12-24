"""
带工具调用（function calling）的 Agent Tool 抽象
Auto-generated module skeleton.
"""

"""Agent tool abstraction with function-calling support (2026-12-25)."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class ToolSpec:
    """Schema describing a callable tool exposed to an LLM."""

    name: str
    description: str
    parameters: Dict[str, Any] = field(default_factory=dict)

    def to_openai_schema(self) -> Dict[str, Any]:
        """Render the spec into an OpenAI-style function schema."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {"type": "object", "properties": self.parameters},
            },
        }


class Tool:
    """A named callable with a JSON-schema spec and argument validation."""

    def __init__(self, spec: ToolSpec, func: Callable[..., Any]) -> None:
        self.spec = spec
        self._func = func

    def invoke(self, arguments: Dict[str, Any]) -> Any:
        """Validate required params and execute the underlying function."""
        required = [k for k, v in self.spec.parameters.items() if v.get("required")]
        missing = [k for k in required if k not in arguments]
        if missing:
            raise ValueError(f"Tool {self.spec.name!r} missing args: {missing}")
        return self._func(**arguments)


class ToolRegistry:
    """Registry that dispatches LLM function calls to registered tools."""

    def __init__(self) -> None:
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        """Add a tool under its spec name; raises on duplicates."""
        if tool.spec.name in self._tools:
            raise ValueError(f"Duplicate tool: {tool.spec.name!r}")
        self._tools[tool.spec.name] = tool

    def schemas(self) -> List[Dict[str, Any]]:
        """Return all tool schemas for the LLM request payload."""
        return [t.spec.to_openai_schema() for t in self._tools.values()]

    def dispatch(self, call: Dict[str, Any]) -> Dict[str, Any]:
        """Handle a function call dict, returning a serializable result."""
        name = call.get("name", "")
        payload = call.get("arguments", {})
        if isinstance(payload, str):
            payload = json.loads(payload or "{}")
        tool = self._tools.get(name)
        if tool is None:
            return {"name": name, "ok": False, "error": f"unknown tool {name!r}"}
        try:
            result = tool.invoke(payload)
            return {"name": name, "ok": True, "result": result}
        except Exception as exc:  # noqa: BLE001 - surface errors to the model
            return {"name": name, "ok": False, "error": str(exc)}


def _add(a: int, b: int) -> int:
    return a + b


def _echo(text: str) -> str:
    return text


def _fake_llm_step(schemas: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Placeholder LLM: returns the tool calls the model would emit."""
    assert any(s["function"]["name"] == "add" for s in schemas)
    return [
        {"name": "add", "arguments": {"a": 3, "b": 4}},
        {"name": "echo", "arguments": '{"text": "hi"}'},
        {"name": "nope", "arguments": {}},
    ]


if __name__ == "__main__":
    registry = ToolRegistry()
    registry.register(Tool(ToolSpec("add", "Add two ints", {"a": {"type": "integer"}, "b": {"type": "integer"}}), _add))
    registry.register(Tool(ToolSpec("echo", "Echo text", {"text": {"type": "string", "required": True}}), _echo))
    for call in _fake_llm_step(registry.schemas()):
        print(json.dumps(registry.dispatch(call), ensure_ascii=False))
