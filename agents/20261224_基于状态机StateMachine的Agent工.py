"""
基于状态机（State Machine）的 Agent 工作流
Auto-generated module skeleton.
"""

"""State machine driven agent workflow. Date: 2026-12-24."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Dict, List, Optional


class State(str, Enum):
    """Workflow states of the agent."""
    PLAN = "plan"
    ACT = "act"
    OBSERVE = "observe"
    DONE = "done"
    FAILED = "failed"


@dataclass
class Context:
    """Shared mutable context passed through every transition."""
    goal: str
    steps: List[str] = field(default_factory=list)
    observations: List[str] = field(default_factory=list)
    max_steps: int = 3

    @property
    def finished(self) -> bool:
        return len(self.steps) >= self.max_steps


def fake_llm(prompt: str) -> str:
    """Placeholder for an LLM call; returns a deterministic fake response."""
    return f"result for: {prompt}"


class AgentWorkflow:
    """A state machine that drives an agent loop: plan -> act -> observe -> done."""

    def __init__(self, goal: str, max_steps: int = 3) -> None:
        self.ctx = Context(goal=goal, max_steps=max_steps)
        self.state: State = State.PLAN
        self._transitions: Dict[State, Callable[[Context], State]] = {
            State.PLAN: self._plan,
            State.ACT: self._act,
            State.OBSERVE: self._observe,
        }

    def _plan(self, ctx: Context) -> State:
        """Decompose the goal into a single next step."""
        ctx.steps.append(f"step-{len(ctx.steps) + 1}")
        return State.ACT

    def _act(self, ctx: Context) -> State:
        """Execute the current step via the model."""
        ctx.observations.append(fake_llm(f"{ctx.goal} | {ctx.steps[-1]}"))
        return State.OBSERVE

    def _observe(self, ctx: Context) -> State:
        """Decide whether to continue looping or finish."""
        return State.DONE if ctx.finished else State.PLAN

    def run(self) -> State:
        """Run until a terminal state is reached; returns the final state."""
        try:
            while self.state not in (State.DONE, State.FAILED):
                handler: Optional[Callable[[Context], State]] = self._transitions.get(self.state)
                if handler is None:
                    self.state = State.FAILED
                    break
                self.state = handler(self.ctx)
        except Exception:
            self.state = State.FAILED
        return self.state


if __name__ == "__main__":
    workflow = AgentWorkflow(goal="write a report on state machines", max_steps=3)
    final = workflow.run()
    print(f"final state: {final.value}")
    print(f"steps: {workflow.ctx.steps}")
    print(f"observations: {workflow.ctx.observations}")
