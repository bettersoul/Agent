"""
agnet Loop 设计框架
Auto-generated module skeleton.
"""

"""Agent Loop design framework — 2026-12-25."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class Step:
    """A single loop iteration record."""
    index: int
    thought: str
    action: Optional[str] = None
    observation: Any = None
    done: bool = False


@dataclass
class LoopState:
    """Mutable state carried across loop iterations."""
    goal: str
    history: List[Step] = field(default_factory=list)
    max_turns: int = 8

    @property
    def last_observation(self) -> Any:
        return self.history[-1].observation if self.history else None


class AgentLoop:
    """Generic think -> act -> observe loop with pluggable callbacks.

    The framework separates reasoning, tool execution and termination checks so
    each concern can be replaced or tested independently.
    """

    def __init__(
        self,
        think: Callable[[LoopState], str],
        act: Callable[[str, LoopState], Any],
        is_done: Callable[[LoopState], bool],
        max_turns: int = 8,
    ) -> None:
        self.think = think
        self.act = act
        self.is_done = is_done
        self.max_turns = max_turns

    def run(self, goal: str) -> LoopState:
        """Execute the loop until the goal is satisfied or turns run out."""
        state = LoopState(goal=goal, max_turns=self.max_turns)
        for i in range(self.max_turns):
            if self.is_done(state):
                break
            thought = self.think(state)
            action = self._pick_action(thought)
            observation = self.act(action, state) if action else None
            state.history.append(
                Step(index=i, thought=thought, action=action, observation=observation)
            )
        return state

    @staticmethod
    def _pick_action(thought: str) -> Optional[str]:
        """Extract the action name from a thought string, e.g. 'ACTION: search'."""
        for line in thought.splitlines():
            if line.upper().startswith("ACTION:"):
                return line.split(":", 1)[1].strip()
        return None


def demo_think(state: LoopState) -> str:
    """Placeholder LLM call returning a deterministic thought."""
    return f"ACTION: inspect_{len(state.history)}"


def demo_act(action: str, state: LoopState) -> Dict[str, Any]:
    """Placeholder tool dispatcher."""
    return {"tool": action, "goal": state.goal, "ok": True}


def demo_is_done(state: LoopState) -> bool:
    """Stop after two observations."""
    return len(state.history) >= 2


if __name__ == '__main__':
    loop = AgentLoop(demo_think, demo_act, demo_is_done, max_turns=5)
    result = loop.run("demonstrate the agent loop")
    for step in result.history:
        print(f"[{step.index}] {step.thought} -> {step.observation}")
