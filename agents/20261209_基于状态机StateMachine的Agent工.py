"""
基于状态机（State Machine）的 Agent 工作流
Auto-generated module skeleton.
"""

"""State-machine based agent workflow. Date: 2026-12-09."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


def call_llm(prompt: str) -> str:
    """Placeholder LLM call; replace with a real client."""
    return f"[llm] {prompt}"


@dataclass
class State:
    """A named workflow state with an optional handler returning the next state."""

    name: str
    handler: Optional[Callable[["Agent"], str]] = None


class Agent:
    """Executes a finite state machine where each state handler decides the next state."""

    def __init__(self, states: List[State], start: str, max_steps: int = 20) -> None:
        self.states: Dict[str, State] = {s.name: s for s in states}
        self.current: str = start
        self.max_steps: int = max_steps
        self.history: List[str] = []
        self.context: Dict[str, str] = {}
        if start not in self.states:
            raise ValueError(f"start state {start!r} not registered")

    def step(self) -> Optional[str]:
        """Run the current state's handler and return the next state name."""
        state = self.states[self.current]
        self.history.append(self.current)
        if state.handler is None:
            return None
        return state.handler(self)

    def run(self) -> str:
        """Drive the machine until a state returns None; returns the final state."""
        for _ in range(self.max_steps):
            nxt = self.step()
            if nxt is None:
                return self.current
            if nxt not in self.states:
                raise KeyError(f"unknown transition target {nxt!r}")
            self.current = nxt
        raise RuntimeError(f"max steps {self.max_steps} exceeded")


def _plan(a: Agent) -> str:
    a.context["plan"] = call_llm("plan the task")
    return "act"


def _act(a: Agent) -> str:
    a.context["result"] = call_llm(a.context.get("plan", ""))
    return "review"


def _review(a: Agent) -> str:
    return "done" if a.context.get("result") else "act"


def build_agent() -> Agent:
    """Construct the default plan-act-review workflow."""
    return Agent(
        states=[
            State("plan", _plan),
            State("act", _act),
            State("review", _review),
            State("done", None),
        ],
        start="plan",
    )


if __name__ == "__main__":
    agent = build_agent()
    final = agent.run()
    print("final:", final)
    print("history:", " -> ".join(agent.history))
    print("context:", agent.context)
