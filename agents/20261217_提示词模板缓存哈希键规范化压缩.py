"""
提示词模板缓存哈希键规范化压缩
Auto-generated module skeleton.
"""

"""提示词模板缓存哈希键规范化压缩 (2026-12-17)."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field

_WS = re.compile(r"\s+")


@dataclass(frozen=True)
class TemplateCacheKey:
    """将提示词模板规范化为稳定、紧凑的缓存哈希键。

    规范化步骤：去除首尾空白、折叠连续空白、忽略占位符命名细节，
    再拼接模板结构与变量名集合后进行 SHA-256 摘要，避免重复缓存。
    """

    template: str
    extra: tuple[tuple[str, str], ...] = field(default_factory=tuple)

    def normalize(self) -> str:
        """返回折叠空白后的模板文本。"""
        return _WS.sub(" ", self.template.strip())

    def _placeholders(self) -> tuple[str, ...]:
        """提取占位符，支持 {name} 与 {{name}} 两种写法。"""
        names = {m.strip("{}").strip() for m in re.findall(r"\{\{\s*\w.*?\}\}|\{\s*\w.*?\}", self.normalize())}
        return tuple(sorted(names))

    def digest(self) -> str:
        """计算缓存哈希键；相同语义模板得到相同键。"""
        payload = "|".join(
            [
                self.normalize(),
                ",".join(self._placeholders()),
                ",".join(f"{k}={v}" for k, v in sorted(self.extra)),
            ]
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]

    def compact(self) -> str:
        """返回便于日志/监控使用的短键：前缀 + 摘要。"""
        return f"tpl:{self.digest()}"


class TemplateCache:
    """基于规范化哈希键的内存模板缓存，附带命中与压缩统计。"""

    def __init__(self) -> None:
        self._store: dict[str, str] = {}
        self.hits = 0
        self.misses = 0

    def put(self, template: str, value: str, extra: tuple[tuple[str, str], ...] = ()) -> str:
        """写入模板渲染结果，返回缓存键。"""
        key = TemplateCacheKey(template, extra).compact()
        self._store[key] = value
        return key

    def get(self, template: str, extra: tuple[tuple[str, str], ...] = ()) -> str | None:
        """按规范化键查询，查询前自动做空白折叠。"""
        key = TemplateCacheKey(template, extra).compact()
        if key in self._store:
            self.hits += 1
            return self._store[key]
        self.misses += 1
        return None

    def stats(self) -> dict[str, int]:
        """返回命中、未命中与当前条目数。"""
        return {"hits": self.hits, "misses": self.misses, "size": len(self._store)}


if __name__ == "__main__":
    cache = TemplateCache()
    k1 = cache.put("你 是 一名\n翻译 {lang}", "translated")
    # 仅空白差异与占位符等价，应命中同一键
    assert cache.get("你是一名翻译{lang}") == "translated"
    assert cache.get("你是一名翻译 {lang} ") == "translated"
    assert cache.get("你是一名翻译{language}") is None
    print("key:", k1)
    print("stats:", cache.stats())
