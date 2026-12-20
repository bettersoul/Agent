"""
提示词模板缓存哈希键规范化压缩
Auto-generated module skeleton.
"""

"""提示词模板缓存哈希键规范化压缩模块（2026-12-20）。"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Dict, Iterable, List, Mapping, Optional, Tuple

_WS_RE = re.compile(r"\s+")
_DROP_KEYS = frozenset({"trace_id", "request_id", "timestamp", "nonce"})


def _canonical(value: Any) -> Any:
    """递归规范化任意值，去除顺序/空白噪声，保证哈希稳定。"""
    if isinstance(value, Mapping):
        return {str(k): _canonical(v) for k, v in sorted(value.items(), key=lambda kv: str(kv[0])) if str(k) not in _DROP_KEYS}
    if isinstance(value, (list, tuple)):
        return [_canonical(v) for v in value]
    if isinstance(value, str):
        return _WS_RE.sub(" ", value).strip()
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


class PromptTemplateCacheKey:
    """为提示词模板生成规范化、可压缩的缓存哈希键。

    通过规范化空白、键排序、去除易变字段，合并等价模板的缓存条目，
    并支持按命名空间前缀做键压缩，降低缓存键长度。
    """

    def __init__(self, namespace: str = "pt", max_key_len: int = 64) -> None:
        self.namespace: str = namespace
        self.max_key_len: int = max_key_len

    def normalize(self, template: str, variables: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
        """返回归一化的模板描述结构。"""
        return {
            "template": _canonical(template),
            "variables": _canonical(dict(variables or {})),
        }

    def digest(self, template: str, variables: Optional[Mapping[str, Any]] = None) -> str:
        """计算稳定摘要，作为缓存键的压缩核心。"""
        payload = json.dumps(self.normalize(template, variables), ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def make_key(self, template: str, variables: Optional[Mapping[str, Any]] = None) -> str:
        """生成带命名空间的压缩缓存键。"""
        key = f"{self.namespace}:{self.digest(template, variables)}"
        return key[: self.max_key_len]

    @staticmethod
    def compress_keys(keys: Iterable[str], prefix_map: Optional[Mapping[str, str]] = None) -> List[Tuple[str, str]]:
        """用前缀别名压缩一批缓存键，返回 (原键, 压缩键)。"""
        aliases = dict(prefix_map or {})
        out: List[Tuple[str, str]] = []
        for k in keys:
            head, _, tail = k.partition(":")
            short = f"{aliases.get(head, head)}:{tail[:12]}"
            out.append((k, short))
        return out


def demo() -> None:
    """演示规范化后等价模板命中同一缓存键。"""
    cache = PromptTemplateCacheKey(namespace="agent")
    a = cache.make_key("Hello   {name}", {"name": "  Alice ", "trace_id": "x1"})
    b = cache.make_key("Hello {name}", {"name": "Alice", "trace_id": "x2", "timestamp": 1})
    print("key A:", a)
    print("key B:", b)
    print("same:", a == b)
    print("compressed:", cache.compress_keys([a, b], {"agent": "a"}))


if __name__ == '__main__':
    demo()
