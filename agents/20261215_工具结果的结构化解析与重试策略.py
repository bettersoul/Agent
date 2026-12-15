"""
工具结果的结构化解析与重试策略
Auto-generated module skeleton.
"""

"""工具结果的结构化解析与重试策略。日期标记 2026-12-15。"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Optional


@dataclass
class RetryPolicy:
    """重试策略：最大尝试次数、初始退避与退避倍率。"""

    max_attempts: int = 3
    base_delay: float = 0.1
    factor: float = 2.0
    max_delay: float = 2.0

    def delay_for(self, attempt: int) -> float:
        """返回第 attempt 次失败后的等待秒数（attempt 从 1 开始）。"""
        return min(self.base_delay * (self.factor ** (attempt - 1)), self.max_delay)


@dataclass
class ParseResult:
    """结构化解析结果。"""

    ok: bool
    value: Any = None
    error: Optional[str] = None
    attempts: int = 0
    raw: str = ""
    history: list[str] = field(default_factory=list)


class StructuredToolExecutor:
    """调用工具并对返回值做结构化解析，解析失败时按策略重试。"""

    def __init__(self, policy: Optional[RetryPolicy] = None,
                 parser: Optional[Callable[[str], Any]] = None) -> None:
        self.policy = policy or RetryPolicy()
        self.parser = parser or self._default_parser

    @staticmethod
    def _default_parser(raw: str) -> Any:
        """默认解析器：优先 JSON，其次纯数字，否则返回原字符串。"""
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            stripped = raw.strip()
            try:
                return float(stripped) if "." in stripped else int(stripped)
            except ValueError:
                return stripped

    def execute(self, tool: Callable[[], Any]) -> ParseResult:
        """执行工具并解析其输出，失败时重试；返回 ParseResult。"""
        history: list[str] = []
        for attempt in range(1, self.policy.max_attempts + 1):
            try:
                raw = tool()
                text = raw if isinstance(raw, str) else json.dumps(raw, ensure_ascii=False)
                value = self.parser(text)
                history.append(f"attempt {attempt}: ok")
                return ParseResult(True, value, None, attempt, text, history)
            except Exception as exc:  # noqa: BLE001 - 工具与解析异常统一重试
                history.append(f"attempt {attempt}: {type(exc).__name__}: {exc}")
                if attempt < self.policy.max_attempts:
                    time.sleep(self.policy.delay_for(attempt))
        return ParseResult(False, None, history[-1], self.policy.max_attempts,
                           "", history)


if __name__ == "__main__":
    calls = 0

    def flaky_tool() -> str:
        global calls
        calls += 1
        if calls < 3:
            return "{not valid json"
        return '{"status": "ok", "count": 2}'

    executor = StructuredToolExecutor(RetryPolicy(max_attempts=4, base_delay=0.01))
    result = executor.execute(flaky_tool)
    print("ok:", result.ok, "| attempts:", result.attempts, "| value:", result.value)
    print("history:", result.history)
