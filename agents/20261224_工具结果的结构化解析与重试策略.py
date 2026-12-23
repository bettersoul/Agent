"""
工具结果的结构化解析与重试策略
Auto-generated module skeleton.
"""

# 日期标记：2026-12-24
"""工具结果的结构化解析与重试策略模块。"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Optional


@dataclass
class ParseRetryPolicy:
    """工具结果解析与重试策略。

    负责将工具返回的原始文本解析为结构化数据，并在解析失败或结果不完整时
    按指数退避执行有限次重试。``parser`` 接受原始文本返回结构化结果；
    ``validator`` 可选，用于校验解析结果是否可接受。
    """

    max_attempts: int = 3
    base_delay: float = 0.1
    backoff: float = 2.0
    parser: Callable[[str], Any] = json.loads
    validator: Optional[Callable[[Any], bool]] = None
    errors: list[str] = field(default_factory=list)

    def parse(self, raw: str) -> Any:
        """解析并校验工具结果，失败时按策略重试，最终失败则抛出异常。"""
        last_exc: Optional[Exception] = None
        for attempt in range(1, self.max_attempts + 1):
            try:
                data = self._extract(raw)
                result = self.parser(data)
                if self.validator is not None and not self.validator(result):
                    raise ValueError("解析结果未通过校验")
                return result
            except Exception as exc:  # noqa: BLE001
                last_exc = exc
                self.errors.append(f"attempt={attempt}: {exc}")
                if attempt < self.max_attempts:
                    time.sleep(self.base_delay * (self.backoff ** (attempt - 1)))
        raise RuntimeError(f"解析失败，已重试 {self.max_attempts} 次: {last_exc}") from last_exc

    @staticmethod
    def _extract(raw: str) -> str:
        """从工具输出中提取首个 JSON 对象或数组片段，失败则返回原文。"""
        text = raw.strip()
        start = next((i for i, c in enumerate(text) if c in "[{"), -1)
        if start == -1:
            return text
        opener = text[start]
        closer = "]" if opener == "[" else "}"
        depth, in_str, esc = 0, False, False
        for i in range(start, len(text)):
            ch = text[i]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
                continue
            if ch == '"':
                in_str = True
            elif ch == opener:
                depth += 1
            elif ch == closer:
                depth -= 1
                if depth == 0:
                    return text[start:i + 1]
        return text


def fake_llm_call(prompt: str) -> str:
    """占位 LLM 调用接口：返回带噪声的工具结果文本。"""
    return f"工具输出 (prompt={prompt}): {{\"status\": \"ok\", \"items\": [1, 2, 3]}}"


if __name__ == "__main__":
    policy = ParseRetryPolicy(
        max_attempts=3,
        validator=lambda d: isinstance(d, dict) and d.get("status") == "ok",
    )
    raw = fake_llm_call("列出条目")
    data = policy.parse(raw)
    print("解析成功:", data)
    print("重试记录:", policy.errors)

    bad = ParseRetryPolicy(max_attempts=2, base_delay=0.01)
    try:
        bad.parse("不是 JSON 内容")
    except RuntimeError as exc:
        print("预期失败:", exc)
        print("重试记录:", bad.errors)
