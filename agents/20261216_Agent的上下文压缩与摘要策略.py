"""
Agent 的上下文压缩与摘要策略
Auto-generated module skeleton.
"""

"""Agent context compression and summarization strategies (2026-12-16)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Iterable, List, Optional, Sequence


def llm_summarize(text: str) -> str:
    """Placeholder for a real LLM summarization call."""
    return f"[summary] {text[:80]}...({len(text)} chars)"


@dataclass
class Message:
    role: str
    content: str

    @property
    def tokens(self) -> int:
        return max(1, len(self.content) // 4)


@dataclass
class ContextCompressor:
    """Compresses an agent message history to fit a token budget.

    Strategy order: (1) drop oldest non-system turns, (2) summarize the
    dropped span into a single digest message, (3) hard-truncate the tail
    if still over budget.
    """

    max_tokens: int = 2000
    keep_recent: int = 4
    summarizer: Callable[[str], str] = llm_summarize
    _history: List[Message] = field(default_factory=list)

    def add(self, role: str, content: str) -> None:
        self._history.append(Message(role, content))

    def _total(self, msgs: Sequence[Message]) -> int:
        return sum(m.tokens for m in msgs)

    def compress(self, extra: Optional[Iterable[Message]] = None) -> List[Message]:
        """Return a compressed view of the history within the token budget."""
        msgs = list(self._history) + list(extra or [])
        if self._total(msgs) <= self.max_tokens:
            return msgs
        system = [m for m in msgs if m.role == "system"]
        rest = [m for m in msgs if m.role != "system"]
        recent = rest[-self.keep_recent:] if self.keep_recent else []
        dropped = rest[: max(0, len(rest) - len(recent))]
        digest = Message("system", self.summarizer("\n".join(m.content for m in dropped))) if dropped else None
        out = system + ([digest] if digest else []) + recent
        while self._total(out) > self.max_tokens and len(out) > 1:
            victim = out.pop(1 if out[0].role == "system" else 0)
            if victim.role != "system" and out:
                out[1 if out[0].role == "system" else 0].content = out[1 if out[0].role == "system" else 0].content[-self.max_tokens * 4 :]
        return out


if __name__ == "__main__":
    c = ContextCompressor(max_tokens=200, keep_recent=2)
    c.add("system", "You are a helpful agent.")
    for i in range(12):
        c.add("user", f"turn {i}: " + "detail " * 20)
        c.add("assistant", f"reply {i}: " + "answer " * 20)
    for m in c.compress():
        print(f"{m.role}: {m.content[:60]}")
