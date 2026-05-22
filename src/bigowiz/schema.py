"""Pydantic schema for complexity reports — the contract between LLM output
and bigowiz's renderer.

The model emits JSON conforming to ``ComplexityReport``. Anything that doesn't
parse is rejected before reaching downstream code, which keeps the security
boundary on the schema (not on hand-crafted regex over LLM text).
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field


class ComplexityClass(StrEnum):
    """Standard Big-O complexity classes, ordered worst→best is irrelevant for
    serialisation; ordering is handled in :func:`order_rank`.
    """

    O_1 = "O(1)"
    O_LOG_N = "O(log n)"
    O_N = "O(n)"
    O_N_LOG_N = "O(n log n)"
    O_N2 = "O(n^2)"
    O_N3 = "O(n^3)"
    O_2N = "O(2^n)"
    O_N_FACT = "O(n!)"
    UNKNOWN = "unknown"


_RANK = {
    ComplexityClass.O_1: 0,
    ComplexityClass.O_LOG_N: 1,
    ComplexityClass.O_N: 2,
    ComplexityClass.O_N_LOG_N: 3,
    ComplexityClass.O_N2: 4,
    ComplexityClass.O_N3: 5,
    ComplexityClass.O_2N: 6,
    ComplexityClass.O_N_FACT: 7,
    ComplexityClass.UNKNOWN: 99,
}


def order_rank(c: ComplexityClass) -> int:
    """Return a sortable rank where lower is faster."""

    return _RANK[c]


class Complexity(BaseModel):
    """Time + space complexity pair with a per-axis justification."""

    time: ComplexityClass = Field(description="Worst-case time complexity class")
    space: ComplexityClass = Field(description="Worst-case auxiliary space complexity class")
    time_reason: str = Field(min_length=1, description="One-sentence justification for time")
    space_reason: str = Field(min_length=1, description="One-sentence justification for space")


class ReasoningStep(BaseModel):
    """A single step in the model's reasoning trace."""

    step: int = Field(ge=1, description="1-indexed step number")
    note: str = Field(min_length=1, description="What was observed at this step")


class ComplexityReport(BaseModel):
    """Top-level report returned by the analyzer."""

    function_name: str
    complexity: Complexity
    reasoning: list[ReasoningStep] = Field(default_factory=list)
    worst_case_input: str = Field(
        default="",
        description="A short example input that triggers the worst-case behavior",
    )
    confidence: float = Field(ge=0.0, le=1.0, default=0.5)

    def is_quadratic_or_worse(self) -> bool:
        return order_rank(self.complexity.time) >= order_rank(ComplexityClass.O_N2)
