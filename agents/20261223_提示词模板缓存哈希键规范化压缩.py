"""
提示词模板缓存哈希键规范化压缩
Auto-generated module skeleton.
"""

"""Prompt template cache key normalization and compression (2026-12-23)."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Tuple

_WS_RE = re.compile(r"\s+")


def normalize_text(text: str) -> str:
    """Collapse whitespace and strip surrounding blanks."""
    return _WS_RE.sub(" ", text).strip()


def normalize_value(value: Any) -> Any:
    """Recursively normalize strings, mappings and sequences for hashing."""
    if isinstance(value, str):
        return normalize_text(value)
    if isinstance(value, dict):
        return {str(k): normalize_value(v) for k, v in sorted(value.items(), key=lambda kv: str(kv[0]))}
    if isinstance(value, (list, tuple)):
        return [normalize_value(v) for v in value]
    return value


@dataclass(frozen=True)
class CacheKey:
    """Canonical, compressed cache key for a prompt template plus variables."""

    template: str
    variables: Dict[str, Any] = field(default_factory=dict)
    version: str = "v1"

    def canonical_payload(self) -> str:
        """Return a deterministic JSON payload with normalized content."""
        payload = {"v": self.version, "t": normalize_text(self.template), "x": normalize_value(self.variables)}
        return json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True)

    def digest(self, length: int = 40) -> str:
        """Return a truncated SHA-256 hex digest used as the cache key."""
        raw = self.canonical_payload().encode("utf-8")
        return hashlib.sha256(raw).hexdigest()[:length]

    def compressed(self) -> str:
        """Compact key string: version prefix plus digest."""
        return f"{self.version}:{self.digest()}"


class PromptCacheKeyBuilder:
    """Builds deduplicated cache keys while tracking collisions and hit counts."""

    def __init__(self, version: str = "v1") -> None:
        self.version = version
        self._index: Dict[str, str] = {}
        self.hits = 0

    def build(self, template: str, variables: Optional[Dict[str, Any]] = None) -> CacheKey:
        """Create a normalized CacheKey for the given template and variables."""
        key = CacheKey(template=normalize_text(template), variables=normalize_value(variables or {}), version=self.version)
        digest = key.digest()
        payload = key.canonical_payload()
        if digest in self._index:
            if self._index[digest] != payload:
                raise ValueError("hash collision detected for prompt cache key")
            self.hits += 1
        else:
            self._index[digest] = payload
        return key

    def unique_count(self) -> int:
        """Number of distinct payloads seen so far."""
        return len(self._index)


if __name__ == "__main__":
    builder = PromptCacheKeyBuilder()
    tpl = "  Hello   {name},  welcome to   {place}! "
    a = builder.build(tpl, {"name": " Ada ", "place": "London"})
    b = builder.build("Hello {name}, welcome to {place}!", {"place": " London", "name": "Ada"})
    print("key_a:", a.compressed())
    print("same:", a.digest() == b.digest(), "hits:", builder.hits, "unique:", builder.unique_count())
