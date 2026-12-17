"""
工具结果的结构化解析与重试策略
Auto-generated module skeleton.
"""

"""Tool result structured parsing with retry strategy. 2026-12-18"""
from __future__ import annotations

import json
import time
from typing import Any, Callable, Optional, TypeVar

T = TypeVar("T")


class ParseError(ValueError):
    """Raised when a tool result cannot be parsed into the expected structure."""


class RetryPolicy:
    """Bounded retry policy with optional exponential backoff.

    Args:
        max_attempts: Total attempts including the first one. Must be >= 1.
        base_delay: Initial delay in seconds before the first retry.
        backoff: Multiplier applied to the delay after each failed attempt.
    """

    def __init__(self, max_attempts: int = 3, base_delay: float = 0.1, backoff: float = 2.0) -> None:
        if max_attempts < 1:
            raise ValueError("max_attempts must be >= 1")
        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self.backoff = backoff

    def delay_for(self, attempt: int) -> float:
        """Return the sleep duration before retry number `attempt` (0-indexed failures)."""
        return self.base_delay * (self.backoff ** attempt)


def parse_tool_result(raw: str, schema: Callable[[Any], T], *, strict: bool = False) -> T:
    """Parse a raw tool result (JSON text) and validate it with `schema`.

    `schema` receives the decoded object and must return the validated structure
    or raise an exception. When `strict` is True, non-JSON input is rejected;
    otherwise a plain string payload is forwarded to `schema` as-is.
    """
    if not isinstance(raw, str):
        raise ParseError(f"expected str payload, got {type(raw).__name__}")
    text = raw.strip()
    if not text:
        raise ParseError("empty payload")
    try:
        decoded: Any = json.loads(text)
    except json.JSONDecodeError as exc:
        if strict:
            raise ParseError(f"invalid JSON: {exc}") from exc
        decoded = text
    try:
        return schema(decoded)
    except Exception as exc:  # schema-level validation failure
        raise ParseError(f"schema validation failed: {exc}") from exc


def run_with_retry(
    fetch: Callable[[], str],
    schema: Callable[[Any], T],
    policy: Optional[RetryPolicy] = None,
    *,
    strict: bool = False,
    on_error: Optional[Callable[[int, Exception], None]] = None,
) -> T:
    """Call `fetch` then parse its result, retrying on ParseError per `policy`."""
    policy = policy or RetryPolicy()
    last_error: Optional[Exception] = None
    for attempt in range(policy.max_attempts):
        try:
            return parse_tool_result(fetch(), schema, strict=strict)
        except (ParseError, OSError) as exc:
            last_error = exc
            if on_error:
                on_error(attempt, exc)
            if attempt < policy.max_attempts - 1:
                time.sleep(policy.delay_for(attempt))
    raise ParseError(f"failed after {policy.max_attempts} attempts: {last_error}")


if __name__ == "__main__":
    attempts = {"n": 0}

    def flaky_fetch() -> str:
        """Simulate a tool that returns malformed output on the first call."""
        attempts["n"] += 1
        return "not-json" if attempts["n"] == 1 else '{"status": "ok", "value": 42}'

    def schema(obj: Any) -> dict[str, Any]:
        if not isinstance(obj, dict) or "status" not in obj:
            raise ValueError("missing status field")
        return obj

    policy = RetryPolicy(max_attempts=3, base_delay=0.01)
    result = run_with_retry(flaky_fetch, schema, policy, on_error=lambda i, e: print(f"attempt {i} failed: {e}"))
    print("parsed:", result)
