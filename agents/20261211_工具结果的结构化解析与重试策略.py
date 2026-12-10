"""
工具结果的结构化解析与重试策略
Auto-generated module skeleton.
"""

"""工具结果的结构化解析与重试策略模块。

日期标记: 2026-12-11
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


class ParseError(Exception):
    """结构化解析失败时抛出。"""


@dataclass
class RetryPolicy:
    """重试策略配置。

    Attributes:
        max_attempts: 最大尝试次数（含首次）。
        backoff: 每次重试的基础退避秒数，呈线性增长。
        retriable: 判断异常是否可重试的回调。
    """

    max_attempts: int = 3
    backoff: float = 0.0  # 演示中默认不退避，避免拖慢运行
    retriable: Callable[[Exception], bool] = field(
        default=lambda e: isinstance(e, (ParseError, ValueError)),
    )


def parse_structured(raw: Any, schema: Optional[Dict[str, type]] = None) -> Dict[str, Any]:
    """将工具原始输出解析为字典，并按 schema 校验字段类型。

    Args:
        raw: 工具返回的原始数据，可为 JSON 字符串或 dict。
        schema: 可选的字段名到期望类型的映射。

    Returns:
        解析后的字典。

    Raises:
        ParseError: 无法解析或字段类型不符。
    """
    if isinstance(raw, str):
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ParseError(f"JSON 解析失败: {exc}") from exc
    elif isinstance(raw, dict):
        data = raw
    else:
        raise ParseError(f"不支持的结果类型: {type(raw).__name__}")

    if not isinstance(data, dict):
        raise ParseError("结果顶层必须是对象")

    if schema:
        for key, expected in schema.items():
            if key not in data:
                raise ParseError(f"缺少字段: {key}")
            if not isinstance(data[key], expected):
                raise ParseError(
                    f"字段 {key} 类型应为 {expected.__name__}，实际 {type(data[key]).__name__}"
                )
    return data


class ToolResultParser:
    """带重试策略的工具结果解析器。

    封装解析 + 按策略重试，记录每次失败原因，便于上层观察。
    """

    def __init__(self, policy: Optional[RetryPolicy] = None,
                 schema: Optional[Dict[str, type]] = None) -> None:
        self.policy = policy or RetryPolicy()
        self.schema = schema
        self.errors: List[str] = []

    def run(self, fetch: Callable[[], Any]) -> Dict[str, Any]:
        """执行 fetch 并解析其返回，失败时按策略重试。

        Args:
            fetch: 无参可调用对象，返回工具原始结果。

        Returns:
            解析成功的字典。

        Raises:
            ParseError: 所有尝试均失败。
        """
        last_exc: Optional[Exception] = None
        for attempt in range(1, self.policy.max_attempts + 1):
            try:
                return parse_structured(fetch(), self.schema)
            except Exception as exc:  # noqa: BLE001
                last_exc = exc
                self.errors.append(f"attempt {attempt}: {exc}")
                if attempt >= self.policy.max_attempts or not self.policy.retriable(exc):
                    break
        raise ParseError(f"解析在 {len(self.errors)} 次尝试后失败") from last_exc


if __name__ == "__main__":
    calls = {"n": 0}

    def flaky_fetch() -> Any:
        calls["n"] += 1
        # 前两次返回破损 JSON，第三次返回正常结果
        return '{"status": broken' if calls["n"] < 3 else '{"status": "ok", "count": 2}'

    parser = ToolResultParser(schema={"status": str, "count": int})
    result = parser.run(flaky_fetch)
    print("解析结果:", result)
    print("错误记录:", parser.errors)

    bad = ToolResultParser(RetryPolicy(max_attempts=2))
    try:
        bad.run(lambda: '{"a": 1}')
        print("校验通过:", bad.schema)
    except ParseError as e:
        print("预期失败:", e)
