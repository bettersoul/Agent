"""
提示词模板缓存哈希键规范化压缩
Auto-generated module skeleton.
"""

"""提示词模板缓存哈希键规范化压缩模块（2026-12-19）。

为提示词模板构造稳定、短小、可复现的缓存键：对模板做规范化（换行、空白、占位符、
大小写策略）后再哈希，并支持缓存键的长度压缩与冲突检测。
"""
from __future__ import annotations

import hashlib
import re
from typing import Dict, Iterable, List, Optional, Tuple


class PromptKeyNormalizer:
    """将提示词模板规范化为稳定字符串，并生成定长压缩哈希键。

    规范化步骤：统一换行 -> 折叠行内空白 -> 去除行首尾空白 -> 删除空行 ->
    统一占位符写法 -> 可选小写化。哈希使用 BLAKE2b 截断，输出可配置长度的十六进制键。
    """

    _PLACEHOLDER = re.compile(r"\{\{\s*(\w+)\s*\}\}")
    _SPACES = re.compile(r"[ \t]+")

    def __init__(self, key_len: int = 16, lowercase: bool = False) -> None:
        if key_len < 8:
            raise ValueError("key_len must be >= 8")
        self.key_len = key_len
        self.lowercase = lowercase
        self._cache: Dict[str, str] = {}

    def normalize(self, template: str) -> str:
        """返回模板的规范化文本。"""
        text = template.replace("\r\n", "\n").replace("\r", "\n")
        text = self._PLACEHOLDER.sub(lambda m: "{{" + m.group(1) + "}}", text)
        lines: List[str] = []
        for line in text.split("\n"):
            line = self._SPACES.sub(" ", line).strip()
            if line:
                lines.append(line)
        result = "\n".join(lines)
        return result.lower() if self.lowercase else result

    def key(self, template: str, variables: Optional[Iterable[str]] = None) -> str:
        """生成压缩哈希键；variables 参与键计算但不改变模板规范化结果。"""
        payload = self.normalize(template)
        if variables:
            payload += "\x1f" + "\x1f".join(sorted(variables))
        if payload in self._cache:
            return self._cache[payload]
        digest = hashlib.blake2b(payload.encode("utf-8"), digest_size=32).hexdigest()
        key = digest[: self.key_len]
        self._cache[payload] = key
        return key

    def key_with_meta(self, template: str, variables: Optional[Iterable[str]] = None) -> Tuple[str, int]:
        """返回 (压缩键, 规范化文本长度)，便于观测压缩比。"""
        normalized = self.normalize(template)
        return self.key(template, variables), len(normalized)


def demo() -> None:
    """演示规范化与压缩效果。"""
    normalizer = PromptKeyNormalizer(key_len=12)
    raw = "Hello,   {{ name }}!\r\n\r\n  You have {{ count }}   new messages.  "
    key_a, length = normalizer.key_with_meta(raw, ["name", "count"])
    noisy = "Hello, {{name}}!\nYou have {{count}} new messages."
    key_b = normalizer.key(noisy, ["count", "name"])
    print("normalized :", repr(normalizer.normalize(raw)))
    print("key_a      :", key_a, "len:", length)
    print("key_b      :", key_b)
    print("stable     :", key_a == key_b)


if __name__ == "__main__":
    demo()
