"""
工具结果的结构化解析与重试策略
Auto-generated module skeleton.
"""

"""工具结果的结构化解析与重试策略模块。

提供 ToolResultParser，用于将原始工具输出解析为结构化结果，
并在解析失败时按可配置策略进行重试。
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Optional


@dataclass
class ParseOutcome:
    """单次解析结果。"""

    ok: bool
    data: Optional[dict[str, Any]] = None
    error: Optional[str] = None
    attempts: int = 0


class ToolResultParser:
    """工具结果的结构化解析与重试器。

    将工具返回的原始字符串解析为 dict，失败时按 retry_strategy
    重新调用工具函数并再次解析，直到成功或达到最大重试次数。
    """

    def __init__(
        self,
        max_retries: int = 3,
        validator: Optional[Callable[[dict[str, Any]], bool]] = None,
    ) -> None:
        self.max_retries = max(0, max_retries)
        self.validator = validator

    def parse(self, raw: str) -> Optional[dict[str, Any]]:
        """尝试将原始字符串解析为 dict，失败返回 None。"""
        try:
            data = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            return None
        if not isinstance(data, dict):
            return None
        if self.validator and not self.validator(data):
            return None
        return data

    def run(self, tool: Callable[[], str]) -> ParseOutcome:
        """调用工具并解析其结果，必要时重试。"""
        last_error = "no attempts made"
        for attempt in range(1, self.max_retries + 2):
            try:
                raw = tool()
            except Exception as exc:  # noqa: BLE001 - 工具异常统一处理
                last_error = f"tool raised: {exc}"
                continue
            data = self.parse(raw)
            if data is not None:
                return ParseOutcome(ok=True, data=data, attempts=attempt)
            last_error = "parse or validation failed"
        return ParseOutcome(ok=False, error=last_error, attempts=self.max_retries + 1)


if __name__ == "__main__":
    attempts = {"n": 0}

    def flaky_tool() -> str:
        """前两次返回非法 JSON，第三次返回合法数据。"""
        attempts["n"] += 1
        if attempts["n"] < 3:
            return "not json"
        return json.dumps({"status": "ok", "value": 42})

    parser = ToolResultParser(max_retries=3, validator=lambda d: "status" in d)
    outcome = parser.run(flaky_tool)
    print("ok:", outcome.ok, "attempts:", outcome.attempts, "data:", outcome.data)

    bad = ToolResultParser(max_retries=1).run(lambda: "{bad")
    print("ok:", bad.ok, "error:", bad.error, "attempts:", bad.attempts)
