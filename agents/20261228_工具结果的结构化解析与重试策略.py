"""
工具结果的结构化解析与重试策略
Auto-generated module skeleton.
"""

"""工具结果的结构化解析与重试策略 (2026-12-28)。"""
from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)


class ParseError(Exception):
    """结构化解析失败。"""


@dataclass
class ToolResult:
    """工具调用的结构化结果。"""
    ok: bool
    payload: Any = None
    error: Optional[str] = None
    attempts: int = 1
    raw: str = ""


@dataclass
class RetryPolicy:
    """指数退避重试策略配置。"""
    max_attempts: int = 3
    base_delay: float = 0.1
    factor: float = 2.0
    retry_on: tuple = (Exception,)
    backoff: Callable[[int], float] = field(init=False)

    def __post_init__(self) -> None:
        self.backoff = lambda attempt: self.base_delay * (self.factor ** (attempt - 1))

    def should_retry(self, exc: Exception, attempt: int) -> bool:
        return attempt < self.max_attempts and isinstance(exc, self.retry_on)


class ToolResultParser:
    """解析工具输出并带重试地调用工具。"""

    def __init__(self, policy: Optional[RetryPolicy] = None) -> None:
        self.policy = policy or RetryPolicy()

    def parse(self, raw: str) -> Any:
        """将 raw JSON 文本解析为结构化数据。

        Raises:
            ParseError: 文本非法或缺少必需字段。
        """
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ParseError(f"invalid JSON: {exc}") from exc
        if not isinstance(data, dict) or "value" not in data:
            raise ParseError("expected object with 'value' key")
        return data["value"]

    def run(self, fn: Callable[[], str]) -> ToolResult:
        """执行 fn 并解析其结果，失败时按策略重试。"""
        last_exc: Optional[Exception] = None
        for attempt in range(1, self.policy.max_attempts + 1):
            try:
                raw = fn()
                return ToolResult(ok=True, payload=self.parse(raw), attempts=attempt, raw=raw)
            except Exception as exc:  # noqa: BLE001 - 统一重试边界
                last_exc = exc
                logger.warning("attempt %d failed: %s", attempt, exc)
                if not self.policy.should_retry(exc, attempt):
                    break
                delay = self.policy.backoff(attempt)
                logger.info("retrying in %.3fs", delay)
                time.sleep(delay)
        err = f"{type(last_exc).__name__}: {last_exc}"
        return ToolResult(ok=False, error=err, attempts=self.policy.max_attempts)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    calls = {"n": 0}

    def flaky_tool() -> str:
        calls["n"] += 1
        if calls["n"] < 3:
            return "not-json"
        return json.dumps({"value": {"sum": 42}})

    parser = ToolResultParser(RetryPolicy(max_attempts=4, base_delay=0.01))
    result = parser.run(flaky_tool)
    print(f"ok={result.ok} payload={result.payload} attempts={result.attempts}")
    print(parser.parse('{"value": 7}'))
