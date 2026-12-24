"""
工具结果的结构化解析与重试策略
Auto-generated module skeleton.
"""

"""工具结果的结构化解析与重试策略模块。日期标记: 2026-12-24"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

__all__ = ["ToolResult", "ParseError", "ToolResultParser", "RetryPolicy", "RetryableToolRunner"]


class ParseError(ValueError):
    """工具结果无法按预期结构解析时抛出。"""


@dataclass
class ToolResult:
    """单次工具调用的解析结果。"""

    ok: bool
    data: Optional[dict[str, Any]] = None
    error: Optional[str] = None
    attempts: int = 1
    latency: float = 0.0


@dataclass
class RetryPolicy:
    """重试策略配置：最大次数、基础退避、是否指数增长。"""

    max_attempts: int = 3
    base_delay: float = 0.1
    exponential: bool = True
    retry_on_parse_error: bool = True
    sleep: Callable[[float], None] = time.sleep

    def delay_for(self, attempt: int) -> float:
        """计算第 attempt 次失败后的等待秒数（attempt 从 1 开始）。"""
        if attempt <= 0:
            return 0.0
        return self.base_delay * (2 ** (attempt - 1)) if self.exponential else self.base_delay


class ToolResultParser:
    """将工具的原始响应（字符串/字典）解析为结构化 ToolResult。"""

    def __init__(self, required_keys: tuple[str, ...] = ("status", "data")) -> None:
        self.required_keys = required_keys

    def parse(self, raw: Any) -> ToolResult:
        """解析原始响应，失败时返回 ok=False 并携带错误信息。"""
        try:
            payload = json.loads(raw) if isinstance(raw, (str, bytes)) else raw
            if not isinstance(payload, dict):
                raise ParseError(f"期望 dict，实际为 {type(payload).__name__}")
            missing = [k for k in self.required_keys if k not in payload]
            if missing:
                raise ParseError(f"缺少必需字段: {', '.join(missing)}")
            if payload.get("status") != "ok":
                return ToolResult(ok=False, error=str(payload.get("error") or payload.get("status")))
            return ToolResult(ok=True, data=payload)
        except (json.JSONDecodeError, ParseError, TypeError) as exc:
            return ToolResult(ok=False, error=f"{type(exc).__name__}: {exc}")


class RetryableToolRunner:
    """组合解析器与重试策略，执行可重试的工具调用。"""

    def __init__(self, parser: ToolResultParser, policy: Optional[RetryPolicy] = None) -> None:
        self.parser = parser
        self.policy = policy or RetryPolicy()

    def run(self, call: Callable[[], Any]) -> ToolResult:
        """执行 call 并按策略重试；返回最后一次解析结果。"""
        start = time.perf_counter()
        last: ToolResult = ToolResult(ok=False, error="未执行")
        for attempt in range(1, self.policy.max_attempts + 1):
            try:
                last = self.parser.parse(call())
                last.attempts = attempt
            except Exception as exc:  # 工具自身抛错也视为一次失败
                last = ToolResult(ok=False, error=f"call failed: {exc}", attempts=attempt)
            if last.ok or not self.policy.retry_on_parse_error:
                break
            if attempt < self.policy.max_attempts:
                self.policy.sleep(self.policy.delay_for(attempt))
        last.latency = round(time.perf_counter() - start, 4)
        return last


if __name__ == "__main__":
    responses = ["{bad json", json.dumps({"status": "error", "error": "busy"}),
                 json.dumps({"status": "ok", "data": {"value": 42}})]
    runner = RetryableToolRunner(ToolResultParser(), RetryPolicy(max_attempts=3, base_delay=0.01))
    result = runner.run(lambda: responses.pop(0))
    print(result)
