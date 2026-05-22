"""Tests for bigowiz.schema — focused on ordering, validation, and helpers."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from bigowiz.schema import (
    Complexity,
    ComplexityClass,
    ComplexityReport,
    ReasoningStep,
    order_rank,
)


class TestComplexityClass:
    def test_order_rank_strict_ordering(self) -> None:
        ordered = [
            ComplexityClass.O_1,
            ComplexityClass.O_LOG_N,
            ComplexityClass.O_N,
            ComplexityClass.O_N_LOG_N,
            ComplexityClass.O_N2,
            ComplexityClass.O_N3,
            ComplexityClass.O_2N,
            ComplexityClass.O_N_FACT,
        ]
        ranks = [order_rank(c) for c in ordered]
        assert ranks == sorted(ranks), "complexity classes must be strictly increasing"
        assert len(set(ranks)) == len(ranks), "ranks must be unique"

    def test_unknown_is_last(self) -> None:
        assert order_rank(ComplexityClass.UNKNOWN) > order_rank(ComplexityClass.O_N_FACT)


class TestComplexity:
    def test_round_trip(self) -> None:
        c = Complexity(
            time=ComplexityClass.O_N_LOG_N,
            space=ComplexityClass.O_N,
            time_reason="merge sort divides",
            space_reason="aux array",
        )
        dumped = c.model_dump()
        assert dumped["time"] == "O(n log n)"
        assert Complexity.model_validate(dumped) == c

    def test_empty_reason_rejected(self) -> None:
        with pytest.raises(ValidationError):
            Complexity(
                time=ComplexityClass.O_1,
                space=ComplexityClass.O_1,
                time_reason="",
                space_reason="ok",
            )


class TestComplexityReport:
    def test_quadratic_or_worse_helper(self) -> None:
        for cls in [ComplexityClass.O_N2, ComplexityClass.O_N3, ComplexityClass.O_2N]:
            report = ComplexityReport(
                function_name="f",
                complexity=Complexity(
                    time=cls,
                    space=ComplexityClass.O_1,
                    time_reason="r",
                    space_reason="r",
                ),
            )
            assert report.is_quadratic_or_worse() is True

        for cls in [ComplexityClass.O_1, ComplexityClass.O_LOG_N, ComplexityClass.O_N]:
            report = ComplexityReport(
                function_name="f",
                complexity=Complexity(
                    time=cls,
                    space=ComplexityClass.O_1,
                    time_reason="r",
                    space_reason="r",
                ),
            )
            assert report.is_quadratic_or_worse() is False

    def test_confidence_bounds(self) -> None:
        with pytest.raises(ValidationError):
            ComplexityReport(
                function_name="f",
                complexity=Complexity(
                    time=ComplexityClass.O_1,
                    space=ComplexityClass.O_1,
                    time_reason="r",
                    space_reason="r",
                ),
                confidence=1.5,
            )

    def test_reasoning_step_indices_are_validated(self) -> None:
        with pytest.raises(ValidationError):
            ReasoningStep(step=0, note="bad")
