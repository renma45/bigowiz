"""Tests for bigowiz.analyzer using the FakeClient fixture."""

from __future__ import annotations

import pytest

from bigowiz.analyzer import AnalyzerError
from bigowiz.schema import ComplexityClass


class TestAnalyzeHappyPath:
    def test_canonical_report_round_trip(self, make_analyzer, sample_report_payload) -> None:
        analyzer = make_analyzer(sample_report_payload)
        report = analyzer.analyze("def linear_search(xs, t):\n    for x in xs:\n        if x == t: return True")
        assert report.function_name == "linear_search"
        assert report.complexity.time == ComplexityClass.O_N
        assert report.complexity.space == ComplexityClass.O_1
        assert len(report.reasoning) == 2
        assert report.confidence == 0.95


class TestRecovery:
    def test_strips_markdown_fence(self, make_analyzer, sample_report_payload) -> None:
        import json

        fenced = "```json\n" + json.dumps(sample_report_payload) + "\n```"
        analyzer = make_analyzer(fenced)
        report = analyzer.analyze("def linear_search(xs, t): pass")
        assert report.function_name == "linear_search"

    def test_strips_prose_around_json(self, make_analyzer, sample_report_payload) -> None:
        import json

        noisy = (
            "Here's the report you asked for:\n\n"
            + json.dumps(sample_report_payload)
            + "\n\nLet me know if you want anything else."
        )
        analyzer = make_analyzer(noisy)
        report = analyzer.analyze("def linear_search(xs, t): pass")
        assert report.function_name == "linear_search"


class TestErrors:
    def test_empty_source_rejected(self, make_analyzer, sample_report_payload) -> None:
        analyzer = make_analyzer(sample_report_payload)
        with pytest.raises(AnalyzerError, match="empty"):
            analyzer.analyze("   \n  ")

    def test_invalid_json_rejected(self, make_analyzer) -> None:
        analyzer = make_analyzer("not json at all { ]")
        with pytest.raises(AnalyzerError, match="valid JSON"):
            analyzer.analyze("def f(): pass")

    def test_schema_violation_rejected(self, make_analyzer) -> None:
        bad = {
            "function_name": "f",
            "complexity": {
                "time": "O(squiggle)",
                "space": "O(1)",
                "time_reason": "r",
                "space_reason": "r",
            },
            "reasoning": [],
            "worst_case_input": "",
            "confidence": 0.5,
        }
        analyzer = make_analyzer(bad)
        with pytest.raises(AnalyzerError, match="schema validation"):
            analyzer.analyze("def f(): pass")

    def test_confidence_out_of_range_rejected(self, make_analyzer) -> None:
        bad = {
            "function_name": "f",
            "complexity": {
                "time": "O(1)",
                "space": "O(1)",
                "time_reason": "r",
                "space_reason": "r",
            },
            "reasoning": [{"step": 1, "note": "n"}],
            "worst_case_input": "",
            "confidence": 2.0,
        }
        analyzer = make_analyzer(bad)
        with pytest.raises(AnalyzerError):
            analyzer.analyze("def f(): pass")
