"""
Agent 的反射/自我批评（Reflection）机制
Auto-generated module skeleton.
"""

"""Agent reflection / self-criticism mechanism. Date mark: 2026-12-25."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

LLM: Callable[[str], str] = lambda prompt: "[LLM placeholder]"


@dataclass
class Reflection:
    """Stores a single self-criticism round for an agent output."""

    draft: str
    critique: str
    revision: str
    score: float = 0.0
    round_index: int = 0


class ReflectiveAgent:
    """Agent that improves its answer by critiquing and revising its own drafts.

    The loop: draft -> critique -> revise, repeated until the critic returns
    a high enough score or ``max_rounds`` is reached. Each round is kept in
    ``history`` so callers can inspect the reasoning trace.
    """

    def __init__(self, max_rounds: int = 3, threshold: float = 0.8,
                 llm: Optional[Callable[[str], str]] = None) -> None:
        self.max_rounds = max_rounds
        self.threshold = threshold
        self.llm = llm or LLM
        self.history: List[Reflection] = []

    def _draft(self, task: str) -> str:
        return self.llm(f"Answer the task concisely:\n{task}")

    def _critique(self, task: str, draft: str) -> tuple[str, float]:
        raw = self.llm(f"Critique the answer. Return 'score: <0-1>' then notes.\n"
                       f"Task: {task}\nAnswer: {draft}")
        score = 0.0
        for token in raw.replace("\n", " ").split():
            try:
                score = float(token.rstrip(",."))
                break
            except ValueError:
                continue
        return raw, min(max(score, 0.0), 1.0)

    def _revise(self, task: str, draft: str, critique: str) -> str:
        return self.llm(f"Revise the answer using the critique.\n"
                        f"Task: {task}\nAnswer: {draft}\nCritique: {critique}")

    def run(self, task: str) -> str:
        """Run the reflection loop and return the final, best answer."""
        current = self._draft(task)
        for i in range(self.max_rounds):
            critique, score = self._critique(task, current)
            revised = self._revise(task, current, critique)
            self.history.append(Reflection(current, critique, revised, score, i))
            current = revised
            if score >= self.threshold:
                break
        return current

    def trace(self) -> List[Dict[str, object]]:
        """Return a serializable view of the reflection history."""
        return [{"round": r.round_index, "score": r.score, "draft": r.draft,
                 "critique": r.critique, "revision": r.revision} for r in self.history]


if __name__ == "__main__":
    demo_llm = lambda p: "score: 0.6\nNeeds a concrete example." if "Critique" in p else "Draft answer."
    agent = ReflectiveAgent(max_rounds=2, threshold=0.8, llm=demo_llm)
    final = agent.run("Explain reflection in AI agents.")
    print("FINAL:", final)
    for entry in agent.trace():
        print(f"round={entry['round']} score={entry['score']}")
