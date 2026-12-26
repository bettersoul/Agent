"""
工具结果的结构化解析与重试策略
Auto-generated module skeleton.
"""

"""工具结果的结构化解析与重试策略模块。日期标记：2026-12-27。"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class ParseResult:
    """单次工具结果解析的结果快照。"""
    ok: bool
    data: Any = None
    error: Optional[str] = None
    attempts: int = 1


class StructuredParser:
    """将工具返回的原始值解析为结构化数据，并在失败时按策略重试。

    支持的解析器：
        - ``"json"``：解析 JSON 字符串，要求顶层为 dict。
        - ``"lines"``：按行切分并去除空行，返回 list[str]。
        - 自定义 ``Callable[[Any], Any]``。

    重试策略采用指数退避，``delay = backoff * (2 ** (attempt - 1))``，
    并受 ``max_delay`` 上限约束。
    """

    def __init__(
        self,
        parser: Any = "json",
        max_attempts: int = 3,
        backoff: float = 0.1,
        max_delay: float = 2.0,
        required_keys: Optional[List[str]] = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.parser = parser
        self.max_attempts = max(1, max_attempts)
        self.backoff = backoff
        self.max_delay = max_delay
        self.required_keys = required_keys or []
        self._sleep = sleep

    def _parse_once(self, raw: Any) -> Any:
        """执行一次解析；失败时抛出异常。"""
        if callable(self.parser):
            data = self.parser(raw)
        elif self.parser == "json":
            data = json.loads(raw) if isinstance(raw, str) else raw
            if not isinstance(data, dict):
                raise ValueError("json result must be an object")
        elif self.parser == "lines":
            text = raw if isinstance(raw, str) else str(raw)
            data = [ln.strip() for ln in text.splitlines() if ln.strip()]
        else:
            raise ValueError(f"unknown parser: {self.parser!r}")

        if isinstance(data, dict):
            missing = [k for k in self.required_keys if k not in data]
            if missing:
                raise KeyError(f"missing required keys: {missing}")
        return data

    def parse(self, raw: Any) -> ParseResult:
        """解析原始值，失败时按退避策略重试，返回最终结果。"""
        last_error = ""
        for attempt in range(1, self.max_attempts + 1):
            try:
                return ParseResult(ok=True, data=self._parse_once(raw), attempts=attempt)
            except Exception as exc:  # noqa: BLE001 - 统一收敛解析错误
                last_error = f"{type(exc).__name__}: {exc}"
                if attempt == self.max_attempts:
                    break
                delay = min(self.backoff * (2 ** (attempt - 1)), self.max_delay)
                if delay > 0:
                    self._sleep(delay)
        return ParseResult(ok=False, error=last_error, attempts=self.max_attempts)


class ToolDispatcher:
    """调用工具并解析其输出，汇总解析成功率供上层观测。"""

    def __init__(self, parser: StructuredParser, tool: Callable[[], Any]) -> None:
        self.parser = parser
        self.tool = tool
        self.stats: Dict[str, int] = {"success": 0, "failure": 0}

    def dispatch(self) -> ParseResult:
        """执行工具并返回结构化解析结果。"""
        try:
            raw = self.tool()
        except Exception as exc:  # noqa: BLE001 - 工具自身异常视为失败
            self.stats["failure"] += 1
            return ParseResult(ok=False, error=f"ToolError: {exc}")
        result = self.parser.parse(raw)
        self.stats["success" if result.ok else "failure"] += 1
        return result


if __name__ == "__main__":
    parser = StructuredParser(parser="json", max_attempts=3, backoff=0.01, required_keys=["status"])
    good = ToolDispatcher(parser, lambda: '{"status": "ok", "items": [1, 2]}').dispatch()
    bad = ToolDispatcher(parser, lambda: '{"items": []}').dispatch()
    lines = StructuredParser(parser="lines").parse("a\n\n b \nc")
    print(good)
    print(bad)
    print(lines)
