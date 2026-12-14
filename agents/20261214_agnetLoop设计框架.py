"""
agnet Loop 设计框架
Auto-generated module skeleton.
"""

"""Agent Loop design framework (minimal, stdlib only). Date: 2026-12-14"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Iterable, Protocol


class Step(Protocol):
    """A single loop step: mutates context and returns a control signal."""

    def __call__(self, ctx: "Context") -> "Signal": ...


@dataclass
class Signal:
    """Control signal returned by a step."""

    kind: str  # 'continue' | 'stop' | 'error'
    detail: str = ""


@dataclass
class Context:
    """Shared mutable state passed through every step of the loop."""

    goal: str
    history: list[str] = field(default_factory=list)
    data: dict[str, object] = field(default_factory=dict)


@dataclass
class AgentLoop:
    """Runs ordered steps against a Context until stop or max_iterations.

    The loop is deliberately tiny: each iteration invokes every step in order,
    records its signal, and stops early on 'stop' or 'error'. This keeps the
    control flow inspectable while still supporting retries via state.
    """

    steps: list[Step]
    max_iterations: int = 5
    ctx: Context | None = None

    def __post_init__(self) -> None:
        if self.ctx is None:
            self.ctx = Context(goal="demo")

    def run(self) -> list[Signal]:
        """Execute steps repeatedly; return all recorded signals."""
        assert self.ctx is not None
        signals: list[Signal] = []
        for i in range(self.max_iterations):
            self.ctx.history.append(f"iter-{i}")
            for step in self.steps:
                sig = step(self.ctx)
                signals.append(sig)
                if sig.kind in ("stop", "error"):
                    return signals
        return signals


def llm_placeholder(prompt: str) -> str:
    """Stub LLM call; replace with a real client in production."""
    return f"[llm] echo: {prompt}"


def make_planner() -> Step:
    def plan(ctx: Context) -> Signal:
        ctx.data["plan"] = llm_placeholder(ctx.goal)
        return Signal("continue", "planned")
    return plan


def make_stopper(max_iters: int) -> Step:
    def stop(ctx: Context) -> Signal:
        if len(ctx.history) >= max_iters:
            return Signal("stop", "reached limit")
        return Signal("continue")
    return stop


if __name__ == "__main__":
    loop = AgentLoop(
        steps=[make_planner(), make_stopper(3)],
        max_iterations=5,
        ctx=Context(goal="ship the agent loop"),
    )
    for s in loop.run():
        print(s.kind, s.detail)
    print("history:", loop.ctx.history)  # type: ignore[union-attr]
